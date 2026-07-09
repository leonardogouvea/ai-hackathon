"""In-memory session state, shared by the stream/status/events routers.

Single active session is enough for the hackathon demo (see api-contract.md's
"Multi-session support" open question) — no database needed.
"""
import asyncio
import uuid
from datetime import datetime, timezone

from app.models.schemas import ElderlyProfile


class SessionState:
    def __init__(self):
        self.session_id: str | None = None
        self.mode: str | None = None
        self.scenario: str | None = None
        self.speed: float = 1.0
        self.started_at: datetime | None = None
        self.active: bool = False
        self.elderly_profile: ElderlyProfile | None = None
        self.current_activity: str = "unknown"
        self.last_event_at: datetime | None = None
        self.immobility_duration_seconds: float | None = None
        self.last_decision: str | None = None
        self.event_queue: asyncio.Queue | None = None

    def start(
        self,
        mode: str,
        elderly_profile: ElderlyProfile,
        scenario: str | None = None,
        speed: float = 1.0,
    ) -> "SessionState":
        self.session_id = str(uuid.uuid4())
        self.mode = mode
        self.scenario = scenario
        self.speed = speed
        self.started_at = datetime.now(timezone.utc)
        self.active = True
        self.elderly_profile = elderly_profile
        self.current_activity = "unknown"
        self.last_event_at = None
        self.immobility_duration_seconds = None
        self.last_decision = None
        self.event_queue = asyncio.Queue()
        return self

    def stop(self) -> None:
        self.active = False

    async def push_event(self, payload: dict) -> None:
        if self.event_queue is not None:
            await self.event_queue.put(payload)


# Module-level singleton — fine for a single-process hackathon demo.
session_state = SessionState()
