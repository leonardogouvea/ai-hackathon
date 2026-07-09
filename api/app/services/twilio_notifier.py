"""Twilio caregiver notification service.

Sends an SMS and an automated voice call to the caregiver's phone number when
an ALERT fires. Fails gracefully (logs only) when Twilio credentials are absent,
so the rest of the pipeline is never blocked by a missing integration.

Required env vars (all optional — omit to run in dry-run mode):
  TWILIO_ACCOUNT_SID
  TWILIO_AUTH_TOKEN
  TWILIO_FROM_NUMBER   # E.164, e.g. +15005550006
"""

import logging
import os

logger = logging.getLogger(__name__)

_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
_FROM = os.getenv("TWILIO_FROM_NUMBER", "")

_twilio_available = bool(_SID and _TOKEN and _FROM)

if _twilio_available:
    try:
        from twilio.rest import Client as TwilioClient
        _client = TwilioClient(_SID, _TOKEN)
    except ImportError:
        _twilio_available = False
        _client = None
        logger.warning("twilio package not installed — caregiver notifications disabled")
else:
    _client = None


def _build_sms(elder_name: str, summary: str, emergency_number: str) -> str:
    return (
        f"[WiFall Watch] FALL ALERT — {elder_name}\n"
        f"{summary}\n"
        f"Emergency: {emergency_number}"
    )


def _build_twiml(elder_name: str, emergency_number: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response>"
        "<Say voice=\"alice\" language=\"en-US\">"
        f"WiFall Watch alert. A possible fall has been detected for {elder_name}. "
        "Please check on them immediately. "
        f"If you cannot reach them, call the local emergency number: {emergency_number}."
        "</Say>"
        "<Pause length=\"1\"/>"
        "<Say voice=\"alice\" language=\"en-US\">This message will repeat once.</Say>"
        "<Pause length=\"1\"/>"
        f"<Say voice=\"alice\" language=\"en-US\">"
        f"WiFall Watch alert. Possible fall detected for {elder_name}. "
        f"Emergency number: {emergency_number}."
        "</Say>"
        "</Response>"
    )


def notify(
    elder_name: str,
    caregiver_phone: str,
    summary: str,
    emergency_number: str,
    alert_id: str,
) -> bool:
    """Send SMS + voice call to caregiver. Returns True if notifications were sent."""
    if not _twilio_available or not _client:
        logger.warning(
            "[DRY-RUN] Twilio not configured — would notify %s for alert %s",
            caregiver_phone,
            alert_id,
        )
        return False

    sms_body = _build_sms(elder_name, summary, emergency_number)
    twiml = _build_twiml(elder_name, emergency_number)

    try:
        msg = _client.messages.create(body=sms_body, from_=_FROM, to=caregiver_phone)
        logger.info("SMS sent: SID=%s to=%s", msg.sid, caregiver_phone)
    except Exception as exc:
        logger.error("Twilio SMS failed for alert %s: %s", alert_id, exc)

    try:
        call = _client.calls.create(twiml=twiml, from_=_FROM, to=caregiver_phone)
        logger.info("Voice call initiated: SID=%s to=%s", call.sid, caregiver_phone)
    except Exception as exc:
        logger.error("Twilio call failed for alert %s: %s", alert_id, exc)

    return True
