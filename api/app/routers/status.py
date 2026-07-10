from fastapi import APIRouter

from app.models.schemas import SessionStatus
from app.services.session import session_state

router = APIRouter(tags=["status"])


@router.get("/status", response_model=SessionStatus)
async def get_status():
    return SessionStatus(
        session_id=session_state.session_id,
        current_activity=session_state.current_activity,
        last_event_at=session_state.last_event_at,
        immobility_duration_seconds=session_state.immobility_duration_seconds,
        last_decision=session_state.last_decision,
        stream_active=session_state.active,
    )
