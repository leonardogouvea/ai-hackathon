from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import asyncio
import json

router = APIRouter(prefix="/events", tags=["events"])


async def _event_generator():
    # TODO: replace with real CSI event stream (issue #25)
    while True:
        yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"
        await asyncio.sleep(5)


@router.get("")
async def events():
    return StreamingResponse(_event_generator(), media_type="text/event-stream")
