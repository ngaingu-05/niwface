"""Small HTTP client for the receiver's in-memory live status."""
from __future__ import annotations

from typing import Any

import httpx


class LiveReceiverUnavailable(RuntimeError):
    """The local receiver cannot be reached."""


class LiveReceiverClient:
    def __init__(self, base_url: str, timeout: float = 1.5) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def status(self) -> dict[str, Any]:
        try:
            response = httpx.get(f"{self.base_url}/live/status", timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise LiveReceiverUnavailable from exc

    def calibrate(self) -> dict[str, Any]:
        try:
            response = httpx.post(f"{self.base_url}/live/calibrate", timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise LiveReceiverUnavailable from exc
