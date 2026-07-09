"""Sensor ingestion endpoint (#86).

Receives classified events forwarded by the OpenWrt wifallwatch-sensor package
running on the customer's router. Runs the same Gemma reasoning + alert engine
pipeline as the replay/live stream path.
"""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel

from app.models.schemas import CSIEvent
from app.services.alert_engine import alert_engine
from app.services.reasoning import ReasoningService
from app.services.session import session_state

router = APIRouter(prefix="/sensor", tags=["sensor"])

_reasoning = ReasoningService()


class SensorEventRequest(BaseModel):
    activity_class: str
    confidence: float
    immobility_duration_seconds: float | None = None
    session_id: str
    timestamp: str  # ISO 8601


class SensorEventResponse(BaseModel):
    event_id: str
    decision: str | None   # IGNORE / OBSERVE / ALERT / None if LLM unavailable
    alert_fired: bool


def _verify_token(authorization: str | None = Header(default=None)) -> str:
    """Minimal bearer token check — real auth is a post-hackathon concern."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    return authorization.removeprefix("Bearer ").strip()


_VALID_CLASSES = {"fall", "lying", "idle", "transition", "walking"}


@router.post("/event", response_model=SensorEventResponse)
async def sensor_event(body: SensorEventRequest, token: str = Depends(_verify_token)):
    """Receive a classified CSI event from the router sensor and run the full pipeline."""
    if body.activity_class not in _VALID_CLASSES:
        raise HTTPException(status_code=422, detail=f"Unknown activity_class '{body.activity_class}'")

    event = CSIEvent(
        event_id=str(uuid.uuid4()),
        session_id=body.session_id,
        timestamp=datetime.fromisoformat(body.timestamp),
        activity_class=body.activity_class,
        confidence=body.confidence,
        immobility_duration_seconds=body.immobility_duration_seconds,
    )

    session_state.current_activity = body.activity_class
    session_state.last_event_at = datetime.now(timezone.utc)
    session_state.immobility_duration_seconds = body.immobility_duration_seconds

    context = {
        "time_of_day_utc": event.timestamp.strftime("%H:%M"),
        "elderly_profile": session_state.elderly_profile.model_dump() if session_state.elderly_profile else {},
        "recent_activity": body.activity_class,
        "immobility_duration_seconds": body.immobility_duration_seconds,
    }

    reasoning = await _reasoning.reason(event, context)
    if reasoning:
        session_state.last_decision = reasoning.decision

    alert = alert_engine.process(event, reasoning, session_state.elderly_profile)

    # Forward to SSE subscribers (dashboard live view)
    await session_state.push_event({"type": "prediction", "event": event.model_dump(mode="json")})
    if reasoning:
        await session_state.push_event({"type": "reasoning", "decision": reasoning.model_dump(mode="json")})
    if alert:
        await session_state.push_event({"type": "alert", "alert": alert.model_dump(mode="json")})

    return SensorEventResponse(
        event_id=event.event_id,
        decision=reasoning.decision if reasoning else None,
        alert_fired=alert is not None,
    )
