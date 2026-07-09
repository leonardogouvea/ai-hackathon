import json
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from app.services.reasoning import ReasoningService
from app.services.fireworks_client import FireworksClient, FireworksResponse
from app.models.schemas import CSIEvent


def _event(**kwargs) -> CSIEvent:
    defaults = dict(
        event_id="evt-001",
        session_id="ses-001",
        timestamp=datetime(2026, 7, 9, 2, 30, tzinfo=timezone.utc),
        activity_class="fall",
        confidence=0.94,
        immobility_duration_seconds=12.0,
    )
    return CSIEvent(**{**defaults, **kwargs})


_CONTEXT = {
    "time_of_day": "02:30",
    "activity_history": ["walking", "transition", "fall"],
    "elderly_profile": {
        "name": "Maria",
        "age": 82,
        "mobility_level": "low",
        "known_conditions": ["hypertension"],
    },
}


def _mock_client(content: str, success: bool = True, error: str | None = None) -> FireworksClient:
    client = MagicMock(spec=FireworksClient)
    client.chat = AsyncMock(
        return_value=FireworksResponse(content=content, model="test", success=success, error=error)
    )
    return client


ALERT_RESPONSE = json.dumps({
    "decision": "ALERT",
    "confidence": 0.88,
    "justification": "High-confidence fall at 2am with no movement for 12s.",
    "summary": "Possible fall detected for Maria at 02:30 UTC. No movement for 12s. Immediate check recommended.",
})

OBSERVE_RESPONSE = json.dumps({
    "decision": "OBSERVE",
    "confidence": 0.55,
    "justification": "Low confidence fall detection; person may have sat down deliberately.",
    "summary": None,
})

IGNORE_RESPONSE = json.dumps({
    "decision": "IGNORE",
    "confidence": 0.90,
    "justification": "Normal walking pattern detected, no fall indicators.",
    "summary": None,
})


@pytest.mark.asyncio
async def test_reason_returns_alert():
    svc = ReasoningService(client=_mock_client(ALERT_RESPONSE))
    result = await svc.reason(_event(), _CONTEXT)

    assert result is not None
    assert result.decision == "ALERT"
    assert result.confidence == 0.88
    assert result.summary is not None


@pytest.mark.asyncio
async def test_reason_returns_observe():
    svc = ReasoningService(client=_mock_client(OBSERVE_RESPONSE))
    result = await svc.reason(_event(confidence=0.55), _CONTEXT)

    assert result is not None
    assert result.decision == "OBSERVE"
    assert result.summary is None


@pytest.mark.asyncio
async def test_reason_returns_ignore():
    svc = ReasoningService(client=_mock_client(IGNORE_RESPONSE))
    result = await svc.reason(_event(activity_class="walking", confidence=0.90), _CONTEXT)

    assert result is not None
    assert result.decision == "IGNORE"


@pytest.mark.asyncio
async def test_reason_returns_none_on_client_failure():
    svc = ReasoningService(client=_mock_client("", success=False, error="timeout"))
    result = await svc.reason(_event(), _CONTEXT)

    assert result is None


@pytest.mark.asyncio
async def test_reason_returns_none_on_invalid_json():
    svc = ReasoningService(client=_mock_client("not valid json at all"))
    result = await svc.reason(_event(), _CONTEXT)

    assert result is None


@pytest.mark.asyncio
async def test_reason_returns_none_on_invalid_decision_value():
    bad = json.dumps({"decision": "MAYBE", "confidence": 0.5, "justification": "hmm", "summary": None})
    svc = ReasoningService(client=_mock_client(bad))
    result = await svc.reason(_event(), _CONTEXT)

    assert result is None


@pytest.mark.asyncio
async def test_reason_returns_none_when_alert_missing_summary():
    bad = json.dumps({"decision": "ALERT", "confidence": 0.9, "justification": "fall detected", "summary": None})
    svc = ReasoningService(client=_mock_client(bad))
    result = await svc.reason(_event(), _CONTEXT)

    assert result is None


@pytest.mark.asyncio
async def test_prompt_contains_event_fields_and_context():
    svc = ReasoningService(client=_mock_client(ALERT_RESPONSE))
    captured = {}

    async def capture_chat(messages, **kwargs):
        captured["messages"] = messages
        return FireworksResponse(content=ALERT_RESPONSE, model="test", success=True)

    svc._client.chat = capture_chat
    await svc.reason(_event(), _CONTEXT)

    system_msg = captured["messages"][0]["content"]
    user_msg = captured["messages"][1]["content"]

    assert "IGNORE" in system_msg
    assert "OBSERVE" in system_msg
    assert "ALERT" in system_msg

    payload = json.loads(user_msg)
    assert payload["event"]["activity_class"] == "fall"
    assert payload["event"]["confidence"] == 0.94
    assert payload["event"]["immobility_duration_seconds"] == 12.0
    assert payload["context"]["elderly_profile"]["name"] == "Maria"
    assert "walking" in payload["context"]["activity_history"]


@pytest.mark.asyncio
async def test_system_prompt_sent_as_system_role():
    svc = ReasoningService(client=_mock_client(ALERT_RESPONSE))
    captured = {}

    async def capture_chat(messages, **kwargs):
        captured["messages"] = messages
        return FireworksResponse(content=ALERT_RESPONSE, model="test", success=True)

    svc._client.chat = capture_chat
    await svc.reason(_event(), _CONTEXT)

    assert captured["messages"][0]["role"] == "system"
    assert captured["messages"][1]["role"] == "user"
