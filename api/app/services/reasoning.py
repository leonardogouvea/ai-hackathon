import json
from app.models.schemas import CSIEvent, ReasoningDecision
from app.services.fireworks_client import FireworksClient


class ReasoningService:
    def __init__(self, client: FireworksClient | None = None):
        self._client = client or FireworksClient()

    async def reason(self, event: CSIEvent, context: dict) -> ReasoningDecision | None:
        # TODO: full prompt implementation in issue #27
        response = await self._client.chat(
            messages=[{"role": "user", "content": self._build_prompt(event, context)}],
            response_format={"type": "json_object"},
        )
        if not response.success:
            return None
        try:
            data = json.loads(response.content)
            return ReasoningDecision(**data)
        except Exception:
            return None

    def _build_prompt(self, event: CSIEvent, context: dict) -> str:
        # TODO: full prompt in issue #27
        return (
            f"Event: {event.model_dump_json()}\n"
            f"Context: {json.dumps(context)}\n"
            "Reply with JSON: {decision, confidence, justification, summary}"
        )
