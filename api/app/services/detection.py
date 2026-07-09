from app.models.schemas import CSIEvent


class DetectionService:
    """Wraps the CNN-LSTM model inference. Populated in issue #20/#25."""

    def __init__(self, model_path: str | None = None):
        self.model_path = model_path
        self._model = None

    def load(self):
        # TODO: load exported TorchScript / ONNX model (issue #20)
        pass

    async def predict(self, window: list[list[float]]) -> CSIEvent:
        # TODO: run inference on a CSI window and return a CSIEvent
        raise NotImplementedError
