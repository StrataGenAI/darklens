"""Surface web monitor for paste sites, Telegram channels, and IRC."""

import asyncio
from datetime import datetime
from typing import Any

import httpx
import structlog

logger = structlog.get_logger()

# Common paste site endpoints to monitor
PASTE_SITES = [
    "https://pastebin.com/api_scraping.php?limit=50",
    "https://rentry.co/api/recent",
]


class SurfaceMonitor:
    """Monitors surface web sources for threat intelligence."""

    def __init__(self):
        self._running = False
        self._results: list[dict[str, Any]] = []

    async def monitor_paste_sites(self) -> list[dict[str, Any]]:
        """Fetch recent pastes from monitored paste sites."""
        results = []
        async with httpx.AsyncClient(timeout=15) as client:
            for url in PASTE_SITES:
                try:
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else []
                        for item in data[:50]:
                            results.append({
                                "source": "paste_site",
                                "url": item.get("full_url") or item.get("scrape_url", url),
                                "title": item.get("title", "Untitled"),
                                "content": item.get("content", ""),
                                "date": item.get("date", datetime.utcnow().isoformat()),
                            })
                except Exception as e:
                    logger.warning("paste_monitor_error", url=url, error=str(e))
        return results

    async def monitor_telegram_channel(
        self, channel_url: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        """Scrape public Telegram channel messages via the web preview."""
        results = []
        # Telegram public channels have a web preview at t.me/s/channel_name
        web_url = channel_url.replace("t.me/", "t.me/s/")
        async with httpx.AsyncClient(timeout=15) as client:
            try:
                resp = await client.get(web_url)
                if resp.status_code == 200:
                    from bs4 import BeautifulSoup

                    soup = BeautifulSoup(resp.text, "html.parser")
                    messages = soup.find_all(
                        "div", class_="tgme_widget_message_text"
                    )
                    for msg in messages[:limit]:
                        text = msg.get_text(strip=True)
                        if text:
                            results.append({
                                "source": "telegram",
                                "url": channel_url,
                                "content": text,
                                "date": datetime.utcnow().isoformat(),
                            })
            except Exception as e:
                logger.warning("telegram_monitor_error", url=channel_url, error=str(e))
        return results

    async def collect_all(self, telegram_channels: list[str] | None = None) -> list[dict[str, Any]]:
        """Run all monitors and aggregate results."""
        tasks = [self.monitor_paste_sites()]
        for channel in telegram_channels or []:
            tasks.append(self.monitor_telegram_channel(channel))

        all_results = await asyncio.gather(*tasks, return_exceptions=True)
        combined = []
        for result in all_results:
            if isinstance(result, list):
                combined.extend(result)
            elif isinstance(result, Exception):
                logger.error("monitor_task_error", error=str(result))
        return combined


surface_monitor = SurfaceMonitor()
