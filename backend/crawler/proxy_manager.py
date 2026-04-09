"""Tor SOCKS5 proxy management with circuit rotation via stem."""

import asyncio
from typing import Optional

from stem import Signal
from stem.control import Controller
import structlog

from backend.config import settings

logger = structlog.get_logger()


class ProxyManager:
    """Manages Tor proxy connections and circuit rotation."""

    def __init__(self):
        self._request_count: int = 0
        self._rotation_threshold: int = 8
        self._lock = asyncio.Lock()
        self._controller: Optional[Controller] = None

    @property
    def proxy_url(self) -> str:
        return settings.tor_proxy

    def _get_controller(self) -> Controller:
        """Lazy-init the Tor controller connection."""
        if self._controller is None:
            self._controller = Controller.from_port(address=settings.tor_host, port=settings.tor_control_port)
            self._controller.authenticate(password=settings.tor_control_password)
            logger.info("tor_controller_connected", port=settings.tor_control_port)
        return self._controller

    async def rotate_circuit(self) -> None:
        """Request a new Tor circuit (new identity)."""
        async with self._lock:
            try:
                controller = self._get_controller()
                controller.signal(Signal.NEWNYM)
                self._request_count = 0
                logger.info("tor_circuit_rotated")
                # Tor needs a brief pause to build a new circuit
                await asyncio.sleep(1.5)
            except Exception as e:
                logger.error("tor_rotation_failed", error=str(e))
                raise

    async def get_proxy(self) -> str:
        """Get the proxy URL, rotating circuit if needed."""
        async with self._lock:
            self._request_count += 1
            if self._request_count >= self._rotation_threshold:
                self._request_count = 0
        if self._request_count == 0:
            await self.rotate_circuit()
        return self.proxy_url

    def get_circuit_id(self) -> Optional[str]:
        """Get the current Tor circuit ID for tracking."""
        try:
            controller = self._get_controller()
            circuit_info = controller.get_info("circuit-status")
            lines = circuit_info.strip().split("\n")
            if lines:
                return lines[0].split()[0]
        except Exception:
            pass
        return None

    def close(self) -> None:
        """Close the controller connection."""
        if self._controller:
            self._controller.close()
            self._controller = None


# Singleton instance
proxy_manager = ProxyManager()
