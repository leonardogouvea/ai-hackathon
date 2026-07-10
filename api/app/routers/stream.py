import asyncio

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.schemas import ElderlyProfile
from app.services.session import session_state

router = APIRouter(prefix="/stream", tags=["stream"])

_VALID_SCENARIOS = ("real_fall", "false_positive")


class StreamStartRequest(BaseModel):
    mode: str = "replay"  # "replay" | "live" — see docs/api-contract.md
    scenario: str | None = None  # required when mode == "replay"
    speed: float = 1.0
    elderly_profile: ElderlyProfile


@router.post("/start")
async def stream_start(body: StreamStartRequest):
    if body.mode == "replay" and body.scenario not in _VALID_SCENARIOS:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "invalid_scenario", "message": f"Unknown replay scenario '{body.scenario}'"}},
        )
    if session_state.active:
        raise HTTPException(
            status_code=409,
            detail={"error": {"code": "session_already_running", "message": "A stream session is already active"}},
        )

    session_state.start(
        mode=body.mode,
        elderly_profile=body.elderly_profile,
        scenario=body.scenario,
        speed=body.speed,
    )

    if body.mode == "replay":
        from app.services.replay import run_replay
        asyncio.create_task(run_replay(scenario=body.scenario, speed=body.speed))

    return {
        "session_id": session_state.session_id,
        "status": "started",
        "mode": session_state.mode,
        "scenario": session_state.scenario,
        "started_at": session_state.started_at,
    }


@router.post("/stop")
async def stream_stop():
    session_state.stop()
    return {"stopped": True}
