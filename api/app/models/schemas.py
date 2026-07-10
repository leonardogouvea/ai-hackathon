from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    timestamp: datetime
    model_loaded: bool = True


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------


class CaregiverProfile(BaseModel):
    """A person who receives alerts and monitors one or more elderly persons."""

    caregiver_id: str
    name: str
    email: str
    phone: str                   # E.164, e.g. +5511999999999
    country_code: str = "BR"     # ISO 3166-1 alpha-2
    created_at: datetime


class CaregiverCreateRequest(BaseModel):
    name: str
    email: str
    phone: str
    country_code: str = "BR"


class ElderlyPersonProfile(BaseModel):
    """Full stored profile for a monitored elderly person."""

    elderly_id: str
    caregiver_id: str | None = None
    name: str
    age: int
    mobility_level: Literal["low", "medium", "high"]
    known_conditions: list[str] = []
    disabilities: list[str] = []
    notes: str | None = None
    caregiver_phone: str | None = None   # E.164
    country_code: str = "BR"
    created_at: datetime
    updated_at: datetime


class ElderlyPersonCreateRequest(BaseModel):
    caregiver_id: str | None = None
    name: str
    age: int
    mobility_level: Literal["low", "medium", "high"]
    known_conditions: list[str] = []
    disabilities: list[str] = []
    notes: str | None = None
    caregiver_phone: str | None = None
    country_code: str = "BR"


class ElderlyPersonUpdateRequest(BaseModel):
    name: str | None = None
    age: int | None = None
    mobility_level: Literal["low", "medium", "high"] | None = None
    known_conditions: list[str] | None = None
    disabilities: list[str] | None = None
    notes: str | None = None
    caregiver_phone: str | None = None
    country_code: str | None = None


# Lightweight context model — fed into Gemma reasoning on every event.
# Populated from ElderlyPersonProfile or passed inline on stream start.
class ElderlyProfile(BaseModel):
    name: str
    age: int
    mobility_level: Literal["low", "medium", "high"]
    known_conditions: list[str] = []
    disabilities: list[str] = []
    caregiver_phone: str | None = None   # E.164
    country_code: str = "BR"


# ---------------------------------------------------------------------------
# Events and reasoning
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------

AlertSeverity = Literal["warning", "critical"]
AlertType = Literal[
    "fall_detected",
    "fall_no_recovery",
    "extended_immobility",
    "extended_bed_time",
    "no_movement",
]


class Alert(BaseModel):
    alert_id: str
    session_id: str
    triggered_at: datetime
    activity_class: Literal["fall", "lying", "idle", "transition", "walking"]
    confidence: float
    decision_source: Literal["llm", "guardrail", "manual"]
    summary: str | None
    justification: str
    caregiver_notified: bool
    emergency_number: str | None = None
    severity: AlertSeverity = "critical"
    alert_type: AlertType = "fall_detected"
    elderly_id: str | None = None        # links to ElderlyPersonProfile when available


class WarningCreateRequest(BaseModel):
    """Manual trigger for non-fall warnings (from dashboard or monitoring logic)."""

    session_id: str
    alert_type: Literal["extended_immobility", "extended_bed_time", "no_movement"]
    activity_class: Literal["fall", "lying", "idle", "transition", "walking"]
    immobility_duration_seconds: float | None = None
    justification: str
    elderly_id: str | None = None
