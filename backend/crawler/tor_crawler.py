"""Async .onion site crawler via Tor SOCKS5 proxy."""

import asyncio
import hashlib
import time
from typing import Any, Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
import structlog

from backend.crawler.proxy_manager import proxy_manager

logger = structlog.get_logger()

# Per-domain rate limiting: max 1 req/sec
_domain_locks: dict[str, asyncio.Lock] = {}
_domain_last_request: dict[str, float] = {}


def _get_domain(url: str) -> str:
    return urlparse(url).netloc


async def _rate_limit(domain: str) -> None:
    """Enforce 1 request/sec per domain."""
    if domain not in _domain_locks:
        _domain_locks[domain] = asyncio.Lock()

    async with _domain_locks[domain]:
        last = _domain_last_request.get(domain, 0)
        elapsed = time.monotonic() - last
        if elapsed < 1.0:
            await asyncio.sleep(1.0 - elapsed)
        _domain_last_request[domain] = time.monotonic()


async def check_robots_txt(url: str, client: httpx.AsyncClient) -> bool:
    """Check robots.txt for the given URL. Returns True if crawling is allowed."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        resp = await client.get(robots_url, timeout=10)
        if resp.status_code == 200:
            rp = RobotFileParser()
            rp.parse(resp.text.splitlines())
            return rp.can_fetch("*", url)
    except Exception:
        pass
    # If robots.txt is unavailable, allow crawling
    return True


async def fetch_page(
    url: str,
    use_playwright: bool = False,
    respect_robots: bool = True,
    max_retries: int = 3,
) -> Optional[dict[str, Any]]:
    """Fetch a single page through the Tor network.

    Returns:
        Dict with url, html, status_code, fetch_time, tor_circuit_id, content_hash
        or None on failure.
    """
    domain = _get_domain(url)
    proxy_url = await proxy_manager.get_proxy()

    async with httpx.AsyncClient(
        proxy=proxy_url,
        timeout=60,
        follow_redirects=True,
        http2=False,
        headers={"User-Agent": "Mozilla/5.0 (compatible; DarkLens/1.0; research)"},
    ) as client:
        # Check robots.txt compliance
        if respect_robots:
            allowed = await check_robots_txt(url, client)
            if not allowed:
                logger.info("robots_txt_disallowed", url=url)
                return None

        # Exponential backoff retry
        for attempt in range(max_retries):
            try:
                await _rate_limit(domain)
                start = time.monotonic()

                if use_playwright:
                    html, status_code = await _fetch_with_playwright(url, proxy_url)
                else:
                    resp = await client.get(url)
                    html = resp.text
                    status_code = resp.status_code

                fetch_time = round(time.monotonic() - start, 3)
                content_hash = hashlib.sha256(html.encode()).hexdigest()

                result = {
                    "url": url,
                    "html": html,
                    "status_code": status_code,
                    "fetch_time": fetch_time,
                    "tor_circuit_id": proxy_manager.get_circuit_id(),
                    "content_hash": content_hash,
                }
                logger.info(
                    "page_fetched",
                    url=url,
                    status=status_code,
                    fetch_time=fetch_time,
                    attempt=attempt + 1,
                )
                return result

            except Exception as e:
                wait = 2**attempt
                logger.warning(
                    "fetch_retry",
                    url=url,
                    attempt=attempt + 1,
                    error=str(e),
                    wait=wait,
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(wait)

    logger.error("fetch_failed", url=url, max_retries=max_retries)
    return None


async def _fetch_with_playwright(url: str, proxy_url: str) -> tuple[str, int]:
    """Fetch a JS-heavy page using Playwright through Tor."""
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            proxy={"server": proxy_url},
            headless=True,
        )
        page = await browser.new_page()
        try:
            response = await page.goto(url, wait_until="networkidle", timeout=30000)
            html = await page.content()
            status_code = response.status if response else 0
            return html, status_code
        finally:
            await browser.close()


async def crawl_site(
    start_url: str,
    max_depth: int = 1,
    use_playwright: bool = False,
) -> list[dict[str, Any]]:
    """Crawl a site starting from the given URL up to max_depth.

    Returns a list of page result dicts.
    """
    visited: set[str] = set()
    results: list[dict[str, Any]] = []
    queue: list[tuple[str, int]] = [(start_url, 0)]

    while queue:
        url, depth = queue.pop(0)
        if url in visited or depth > max_depth:
            continue
        visited.add(url)

        result = await fetch_page(url, use_playwright=use_playwright)
        if result and result["status_code"] == 200:
            results.append(result)

            # Extract links for further crawling
            if depth < max_depth:
                from backend.parser.extractor import extract_links

                links = extract_links(result["html"], url)
                domain = _get_domain(start_url)
                for link in links:
                    if _get_domain(link) == domain and link not in visited:
                        queue.append((link, depth + 1))

    return results
