import logging
import os
import uuid
from datetime import datetime, timezone

from app.models.schemas import (
    Alert,
    AlertSeverity,
    AlertType,
    CSIEvent,
    ElderlyProfile,
    ReasoningDecision,
)
from app.services.emergency_numbers import get_emergency_number
from app.services import twilio_notifier

logger = logging.getLogger(__name__)

# Thresholds configurable via env vars — see docs/api-contract.md "Safety guardrail"
GUARDRAIL_FALL_CONFIDENCE = float(os.getenv("GUARDRAIL_FALL_CONFIDENCE", "0.85"))
GUARDRAIL_IMMOBILITY_SECONDS = float(os.getenv("GUARDRAIL_IMMOBILITY_SECONDS", "30.0"))

_GUARDRAIL_JUSTIFICATION = (
    "Guardrail: high-confidence fall with prolonged immobility — "
    "alert triggered independently of LLM reasoning."
)


class AlertEngine:
    def __init__(self):
        self._alerts: list[Alert] = []

    def process(
        self,
        event: CSIEvent,
        reasoning: ReasoningDecision | None,
        elderly_profile: ElderlyProfile | None = None,
        elderly_id: str | None = None,
    ) -> Alert | None:
        guardrail = self._guardrail_fires(event)

        emergency_number = get_emergency_number(
            elderly_profile.country_code if elderly_profile else "BR"
        )

        if guardrail:
            summary = (
                reasoning.summary
                if reasoning and reasoning.summary
                else self._template_summary(event, elderly_profile)
            )
            alert = self._make_alert(
                event=event,
                summary=summary,
                justification=_GUARDRAIL_JUSTIFICATION,
                decision_source="guardrail",
                severity="critical",
                alert_type="fall_detected",
                emergency_number=emergency_number,
                elderly_id=elderly_id,
            )
        elif reasoning and reasoning.decision == "ALERT":
            alert = self._make_alert(
                event=event,
                summary=reasoning.summary or self._template_summary(event, elderly_profile),
                justification=reasoning.justification,
                decision_source="llm",
                severity="critical",
                alert_type="fall_detected",
                emergency_number=emergency_number,
                elderly_id=elderly_id,
            )
        else:
            return None

        self._alerts.append(alert)
        self._notify_caregiver(alert, elderly_profile)
        return alert

    def create_warning(
        self,
        session_id: str,
        activity_class: str,
        alert_type: AlertType,
        justification: str,
        elderly_profile: ElderlyProfile | None = None,
        elderly_id: str | None = None,
        immobility_duration_seconds: float | None = None,
    ) -> Alert:
        """Create a non-critical warning alert (extended immobility, bed time, no movement)."""
        name = elderly_profile.name if elderly_profile else "monitored person"
        type_labels: dict[AlertType, str] = {
            "extended_immobility": "Extended immobility detected",
            "extended_bed_time": "Extended time in bed detected",
            "no_movement": "No movement detected",
        }
        summary = f"{type_labels.get(alert_type, 'Warning')} for {name}. {justification}"

        alert = Alert(
            alert_id=str(uuid.uuid4()),
            session_id=session_id,
            triggered_at=datetime.now(timezone.utc),
            activity_class=activity_class,  # type: ignore[arg-type]
            confidence=1.0,
            decision_source="manual",
            summary=summary,
            justification=justification,
            caregiver_notified=False,
            emergency_number=None,
            severity="warning",
            alert_type=alert_type,
            elderly_id=elderly_id,
        )
        self._alerts.append(alert)
        logger.info(
            "[WARNING ALERT] %s — type=%s elderly_id=%s alert_id=%s",
            name,
            alert_type,
            elderly_id,
            alert.alert_id,
        )
        return alert

    def get_alerts(
        self,
        limit: int = 50,
        since: datetime | None = None,
        severity: AlertSeverity | None = None,
        alert_type: AlertType | None = None,
        elderly_id: str | None = None,
    ) -> list[Alert]:
        alerts = self._alerts
        if since:
            alerts = [a for a in alerts if a.triggered_at >= since]
        if severity:
            alerts = [a for a in alerts if a.severity == severity]
        if alert_type:
            alerts = [a for a in alerts if a.alert_type == alert_type]
        if elderly_id:
            alerts = [a for a in alerts if a.elderly_id == elderly_id]
        return list(reversed(alerts))[:limit]

    def _guardrail_fires(self, event: CSIEvent) -> bool:
        return (
            event.activity_class == "fall"
            and event.confidence >= GUARDRAIL_FALL_CONFIDENCE
            and event.immobility_duration_seconds is not None
            and event.immobility_duration_seconds >= GUARDRAIL_IMMOBILITY_SECONDS
        )

    def _make_alert(
        self,
        event: CSIEvent,
        summary: str,
        justification: str,
        decision_source: str,
        severity: AlertSeverity = "critical",
        alert_type: AlertType = "fall_detected",
        emergency_number: str | None = None,
        elderly_id: str | None = None,
    ) -> Alert:
        return Alert(
            alert_id=str(uuid.uuid4()),
            session_id=event.session_id,
            triggered_at=datetime.now(timezone.utc),
            activity_class=event.activity_class,
            confidence=event.confidence,
            decision_source=decision_source,
            summary=summary,
            justification=justification,
            caregiver_notified=False,
            emergency_number=emergency_number,
            severity=severity,
            alert_type=alert_type,
            elderly_id=elderly_id,
        )

    def _template_summary(
        self, event: CSIEvent, profile: ElderlyProfile | None
    ) -> str:
        name = profile.name if profile else "the monitored person"
        immobility = (
            f" No movement for {event.immobility_duration_seconds:.0f}s since impact."
            if event.immobility_duration_seconds
            else ""
        )
        return (
            f"Possible fall detected for {name} at "
            f"{event.timestamp.strftime('%H:%M UTC')}.{immobility} "
            "Immediate check recommended."
        )

    def _notify_caregiver(
        self, alert: Alert, profile: ElderlyProfile | None
    ) -> None:
        name = profile.name if profile else "monitored person"
        logger.warning(
            "[CAREGIVER ALERT] %s — %s (source=%s confidence=%.2f alert_id=%s emergency=%s)",
            name,
            alert.summary,
            alert.decision_source,
            alert.confidence,
            alert.alert_id,
            alert.emergency_number,
        )

        if profile and profile.caregiver_phone:
            notified = twilio_notifier.notify(
                elder_name=name,
                caregiver_phone=profile.caregiver_phone,
                summary=alert.summary or "",
                emergency_number=alert.emergency_number or "112",
                alert_id=alert.alert_id,
            )
            alert.caregiver_notified = notified


# Module-level singleton shared by the alerts router and the inference service (#25).
alert_engine = AlertEngine()
