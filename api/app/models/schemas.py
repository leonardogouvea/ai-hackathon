from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    timestamp: datetime
    model_loaded: bool = True


class ElderlyProfile(BaseModel):
    """See docs/api-contract.md — fed into the Gemma reasoning context on every event."""

    name: str
    age: int
    mobility_level: Literal["low", "medium", "high"]
    known_conditions: list[str] = []
    caregiver_phone: str | None = None  # E.164 format e.g. +5511999999999
    country_code: str = "BR"            # ISO 3166-1 alpha-2, used for emergency number lookup


class CSIEvent(BaseModel):
    event_id: str
    session_id: str
    timestamp: datetime
    activity_class: Literal["fall", "lying", "idle", "transition", "walking"]
    confidence: float
    immobility_duration_seconds: float | None = None


class ReasoningDecision(BaseModel):
    decision: Literal["IGNORE", "OBSERVE", "ALERT"]
    confidence: float
    justification: str
    summary: str | None = None


class SessionStatus(BaseModel):
    session_id: str | None
    current_activity: str
    last_event_at: datetime | None
    immobility_duration_seconds: float | None
    last_decision: Literal["IGNORE", "OBSERVE", "ALERT"] | None
    stream_active: bool


class Alert(BaseModel):
    alert_id: str
    session_id: str
    triggered_at: datetime
    activity_class: Literal["fall", "lying", "idle", "transition", "walking"]
    confidence: float
    decision_source: Literal["llm", "guardrail"]
    summary: str | None
    justification: str
    caregiver_notified: bool
    emergency_number: str | None = None  # Local emergency number for the profile's country
