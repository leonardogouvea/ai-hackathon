import asyncio
import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.services.session import session_state

router = APIRouter(prefix="/events", tags=["events"])


async def _event_generator():
    """Yields SSE-formatted events from the active session queue.

    Sends heartbeats while no session is active so the browser connection
    stays open. Keeps streaming heartbeats after a scenario ends so the
    client doesn't need to reconnect between demos.
    """
    while True:
        queue = session_state.event_queue
        if queue is None:
            yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"
            await asyncio.sleep(2.0)
            continue

        try:
            payload = await asyncio.wait_for(queue.get(), timeout=2.0)
            yield f"data: {json.dumps(payload, default=str)}\n\n"
        except asyncio.TimeoutError:
            yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"


@router.get("")
async def events():
    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
