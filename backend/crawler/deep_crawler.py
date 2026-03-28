"""Deep web crawler for login-gated and non-indexed content."""

import asyncio
from typing import Any, Optional

import httpx
from bs4 import BeautifulSoup
import structlog

from backend.config import settings
from backend.crawler.proxy_manager import proxy_manager

logger = structlog.get_logger()


class DeepCrawler:
    """Crawler for deep web content that may require authentication or form submission."""

    def __init__(self):
        self._sessions: dict[str, httpx.AsyncClient] = {}

    async def _get_session(self, domain: str) -> httpx.AsyncClient:
        """Get or create a persistent session for a domain."""
        if domain not in self._sessions:
            proxy_url = await proxy_manager.get_proxy()
            transport = httpx.AsyncHTTPTransport(proxy=proxy_url)
            self._sessions[domain] = httpx.AsyncClient(
                transport=transport,
                timeout=30,
                follow_redirects=True,
            )
        return self._sessions[domain]

    async def detect_login_form(self, html: str) -> Optional[dict[str, Any]]:
        """Detect login forms in HTML and return form structure."""
        soup = BeautifulSoup(html, "html.parser")
        forms = soup.find_all("form")

        for form in forms:
            inputs = form.find_all("input")
            has_password = any(
                inp.get("type", "").lower() == "password" for inp in inputs
            )
            if has_password:
                action = form.get("action", "")
                method = form.get("method", "POST").upper()
                fields = []
                for inp in inputs:
                    field = {
                        "name": inp.get("name", ""),
                        "type": inp.get("type", "text"),
                        "value": inp.get("value", ""),
                    }
                    if field["name"]:
                        fields.append(field)
                return {"action": action, "method": method, "fields": fields}
        return None

    async def submit_form(
        self,
        url: str,
        form_data: dict[str, str],
        method: str = "POST",
    ) -> Optional[dict[str, Any]]:
        """Submit a form and return the response."""
        from urllib.parse import urlparse

        domain = urlparse(url).netloc
        client = await self._get_session(domain)

        try:
            if method.upper() == "POST":
                resp = await client.post(url, data=form_data)
            else:
                resp = await client.get(url, params=form_data)

            return {
                "url": str(resp.url),
                "html": resp.text,
                "status_code": resp.status_code,
                "cookies": dict(resp.cookies),
            }
        except Exception as e:
            logger.error("form_submit_failed", url=url, error=str(e))
            return None

    async def fetch_authenticated(self, url: str) -> Optional[dict[str, Any]]:
        """Fetch a page using an existing authenticated session."""
        from urllib.parse import urlparse

        domain = urlparse(url).netloc
        client = await self._get_session(domain)

        try:
            resp = await client.get(url)
            return {
                "url": str(resp.url),
                "html": resp.text,
                "status_code": resp.status_code,
            }
        except Exception as e:
            logger.error("authenticated_fetch_failed", url=url, error=str(e))
            return None

    async def close(self) -> None:
        """Close all persistent sessions."""
        for client in self._sessions.values():
            await client.aclose()
        self._sessions.clear()


deep_crawler = DeepCrawler()
