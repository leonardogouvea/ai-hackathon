import logging
import os
import uuid
from datetime import datetime, timezone

from app.models.schemas import Alert, CSIEvent, ElderlyProfile, ReasoningDecision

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
    ) -> Alert | None:
        guardrail = self._guardrail_fires(event)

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
            )
        elif reasoning and reasoning.decision == "ALERT":
            alert = self._make_alert(
                event=event,
                summary=reasoning.summary or self._template_summary(event, elderly_profile),
                justification=reasoning.justification,
                decision_source="llm",
            )
        else:
            return None

        self._alerts.append(alert)
        self._notify_caregiver(alert, elderly_profile)
        return alert

    def get_alerts(
        self, limit: int = 50, since: datetime | None = None
    ) -> list[Alert]:
        alerts = self._alerts
        if since:
            alerts = [a for a in alerts if a.triggered_at >= since]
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
            caregiver_notified=True,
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
            "[CAREGIVER ALERT] %s — %s (source=%s confidence=%.2f alert_id=%s)",
            name,
            alert.summary,
            alert.decision_source,
            alert.confidence,
            alert.alert_id,
        )
        # TODO: swap for real push notification (SMS/WhatsApp/email) post-hackathon


# Module-level singleton shared by the alerts router and the inference service (#25).
alert_engine = AlertEngine()
