import json

from app.models.schemas import CSIEvent, ReasoningDecision
from app.services.fireworks_client import FireworksClient

_SYSTEM_PROMPT = """You are a safety assistant for a privacy-first fall detection system that monitors elderly individuals via WiFi signals.

You receive a classified sensor event and contextual information about the person being monitored.
Your job is to assess whether the event warrants an alert to the family caregiver.

You MUST respond with valid JSON in exactly this format — no extra text, no markdown fences:
{
  "decision": "IGNORE" | "OBSERVE" | "ALERT",
  "confidence": <number between 0.0 and 1.0>,
  "justification": "<concise human-readable reasoning, 1-2 sentences>",
  "summary": "<emergency summary for caregiver and first responders, REQUIRED when decision is ALERT, null otherwise>"
}

Decision guidelines:
- IGNORE: event is clearly not a fall or emergency (normal walking, planned rest, high-confidence idle).
- OBSERVE: event is ambiguous — possible fall but low model confidence, or person may have sat/lain down deliberately; warrants monitoring but no immediate alert.
- ALERT: event strongly suggests an unintended fall or emergency requiring immediate caregiver notification.

Key factors to weigh:
- Model confidence in the detected activity class (higher = more certain)
- Immobility duration after a fall event (longer = more urgent)
- Time of day (nighttime falls are more dangerous and less likely to be self-resolved)
- Elderly profile: age, mobility level, known health conditions
- Recent activity history (a fall after walking is more plausible than from a static idle state)

Be concise. The justification is shown in a live monitoring dashboard."""


class ReasoningService:
    def __init__(self, client: FireworksClient | None = None):
        self._client = client or FireworksClient()

    async def reason(self, event: CSIEvent, context: dict) -> ReasoningDecision | None:
        response = await self._client.chat(
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": self._build_prompt(event, context)},
            ],
            response_format={"type": "json_object"},
        )
        if not response.success:
            return None
        return self._parse(response.content)

    def _build_prompt(self, event: CSIEvent, context: dict) -> str:
        payload = {
            "event": {
                "activity_class": event.activity_class,
                "confidence": round(event.confidence, 4),
                "immobility_duration_seconds": event.immobility_duration_seconds,
            },
            "context": context,
        }
        return json.dumps(payload, ensure_ascii=False)

    def _parse(self, raw: str) -> ReasoningDecision | None:
        try:
            data = json.loads(raw)
            decision = data.get("decision")
            if decision not in ("IGNORE", "OBSERVE", "ALERT"):
                return None
            if decision == "ALERT" and not data.get("summary"):
                return None
            return ReasoningDecision(**data)
        except Exception:
            return None
