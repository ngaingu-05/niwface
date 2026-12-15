"""Small HTTP client for the receiver's in-memory live status."""
from __future__ import annotations

from typing import Any

import httpx


class LiveReceiverClient:
    def __init__(self, base_url: str, timeout: float = 1.5) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def status(self) -> dict[str, Any]:
        response = httpx.get(f"{self.base_url}/live/status", timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def calibrate(self) -> dict[str, Any]:
        response = httpx.post(f"{self.base_url}/live/calibrate", timeout=self.timeout)
        response.raise_for_status()
        return response.json()
