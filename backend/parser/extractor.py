"""HTML content extraction — clean text and link extraction."""

from typing import Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import trafilatura
import structlog

logger = structlog.get_logger()


def extract_text(html: str, url: Optional[str] = None) -> str:
    """Extract clean text from HTML using trafilatura, with BeautifulSoup fallback.

    Args:
        html: Raw HTML content.
        url: Optional source URL for context.

    Returns:
        Extracted clean text, or empty string on failure.
    """
    if not html or not isinstance(html, str) or not html.strip():
        return ""

    # Primary: trafilatura (high-quality extraction)
    try:
        text = trafilatura.extract(
            html,
            url=url,
            include_links=False,
            include_images=False,
            include_tables=True,
            no_fallback=False,
        )
        if text and len(text.strip()) > 50:
            return text.strip()
    except Exception as e:
        logger.debug("trafilatura_failed", error=str(e))

    # Fallback: BeautifulSoup
    try:
        soup = BeautifulSoup(html, "html.parser")
        # Remove script and style elements
        for tag in soup(["script", "style", "nav", "header", "footer", "noscript"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        # Clean up excessive whitespace
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)
    except Exception as e:
        logger.error("text_extraction_failed", error=str(e))
        return ""


def extract_links(html: str, base_url: str) -> list[str]:
    """Extract all absolute URLs from HTML content.

    Args:
        html: Raw HTML content.
        base_url: Base URL for resolving relative links.

    Returns:
        List of absolute URLs found in the page.
    """
    links: list[str] = []
    try:
        soup = BeautifulSoup(html, "html.parser")
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"]
            absolute = urljoin(base_url, href)
            parsed = urlparse(absolute)
            # Only include http(s) and .onion links
            if parsed.scheme in ("http", "https"):
                links.append(absolute)
    except Exception as e:
        logger.error("link_extraction_failed", error=str(e))
    return list(set(links))


def extract_title(html: str) -> str:
    """Extract the page title from HTML."""
    try:
        soup = BeautifulSoup(html, "html.parser")
        title_tag = soup.find("title")
        if title_tag:
            return title_tag.get_text(strip=True)
    except Exception:
        pass
    return "Untitled"
