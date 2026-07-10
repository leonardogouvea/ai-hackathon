"""WiFall Watch — alert forwarding client for the OpenWrt sensor (#86).

Sends classified events and alerts to the WiFall Watch cloud API (or a local
instance) using the same SSE/REST contract as the desktop inference service.
"""
import json
import logging
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

logger = logging.getLogger(__name__)

API_BASE = os.getenv("WIFALLWATCH_API_URL", "https://api.wifallwatch.com")
ACCOUNT_TOKEN = os.getenv("WIFALLWATCH_ACCOUNT_TOKEN", "")


@dataclass
class SensorEvent:
    activity_class: str
    confidence: float
    immobility_duration_seconds: float | None
    session_id: str
    timestamp: str  # ISO 8601 UTC


class AlertClient:
    """Forwards sensor events to the WiFall Watch API."""

    def __init__(self, api_base: str = API_BASE, token: str = ACCOUNT_TOKEN):
        self._api_base = api_base.rstrip("/")
        self._headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }

    def send_event(self, event: SensorEvent) -> bool:
        """POST the classified event to /sensor/event. Returns True on success."""
        payload = json.dumps({
            "activity_class": event.activity_class,
            "confidence": event.confidence,
            "immobility_duration_seconds": event.immobility_duration_seconds,
            "session_id": event.session_id,
            "timestamp": event.timestamp,
        }).encode()

        try:
            req = urllib.request.Request(
                f"{self._api_base}/sensor/event",
                data=payload,
                headers=self._headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5):
                return True
        except urllib.error.URLError as exc:
            logger.warning("[alert_client] Failed to send event: %s", exc)
            return False
