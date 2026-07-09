from pydantic import BaseModel, model_validator
from typing import Literal
from datetime import datetime


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    timestamp: datetime


class ElderlyProfile(BaseModel):
    name: str
    age: int
    mobility_level: Literal["low", "medium", "high"]
    known_conditions: list[str] = []


class ReasoningDecision(BaseModel):
    decision: Literal["IGNORE", "OBSERVE", "ALERT"]
    confidence: float
    justification: str
    summary: str | None = None

    @model_validator(mode="after")
    def summary_required_on_alert(self) -> "ReasoningDecision":
        if self.decision == "ALERT" and not self.summary:
            raise ValueError("summary is required when decision is ALERT")
        return self


class CSIEvent(BaseModel):
    event_id: str
    session_id: str
    timestamp: datetime
    activity_class: Literal["fall", "lying", "idle", "transition", "walking"]
    confidence: float
    immobility_duration_seconds: float | None = None
    reasoning: ReasoningDecision | None = None
    guardrail_triggered: bool = False


class Alert(BaseModel):
    alert_id: str
    session_id: str
    triggered_at: datetime
    activity_class: str
    confidence: float
    decision_source: Literal["llm", "guardrail"]
    summary: str
    justification: str
    caregiver_notified: bool


class SessionStatus(BaseModel):
    session_id: str | None
    current_activity: str
    last_event_at: datetime | None
    immobility_duration_seconds: float | None
    last_decision: Literal["IGNORE", "OBSERVE", "ALERT"] | None
    stream_active: bool
