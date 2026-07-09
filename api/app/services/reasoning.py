from app.models.schemas import CSIEvent, ReasoningDecision


class ReasoningService:
    """Wraps the Fireworks AI / Gemma reasoning call. Populated in issues #26/#27."""

    def __init__(self, api_key: str | None = None, model: str = "accounts/fireworks/models/gemma-3-27b-it"):
        self.api_key = api_key
        self.model = model

    async def reason(self, event: CSIEvent, context: dict) -> ReasoningDecision:
        # TODO: call Fireworks AI with Gemma (issue #26/#27)
        raise NotImplementedError
