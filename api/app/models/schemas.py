from pydantic import BaseModel
from typing import Literal
from datetime import datetime


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    timestamp: datetime


class CSIEvent(BaseModel):
    event_id: str
    timestamp: datetime
    raw_prediction: Literal["fall", "lying", "idle", "transition", "walking"]
    confidence: float


class ReasoningDecision(BaseModel):
    decision: Literal["IGNORE", "OBSERVE", "ALERT"]
    confidence: float
    justification: str
    summary: str | None = None


class Alert(BaseModel):
    alert_id: str
    timestamp: datetime
    event: CSIEvent
    reasoning: ReasoningDecision
    caregiver_notified: bool
