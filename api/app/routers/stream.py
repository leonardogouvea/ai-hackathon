from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/stream", tags=["stream"])


class StreamStartRequest(BaseModel):
    source: str = "replay"
    scenario: str | None = None


@router.post("/start")
async def stream_start(body: StreamStartRequest):
    # TODO: kick off CSI replay or live stream (issue #25)
    return {"started": True, "source": body.source, "scenario": body.scenario}


@router.post("/stop")
async def stream_stop():
    return {"stopped": True}
