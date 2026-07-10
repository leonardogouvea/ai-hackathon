"""Detection service — wraps the exported CNN-LSTM FallDetector for API use (#25).

Maps the UT-HAR 7-class output to the 5 product-level activity classes
used in CSIEvent (fall/lying/idle/transition/walking).
"""
import logging
import os
import sys
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

# MODEL_MODULE_DIR: path to the directory containing inference.py + architecture.py.
# Defaults to <repo_root>/model when running locally; set via env var inside Docker.
_REPO_ROOT = Path(__file__).resolve().parents[3]
_model_module_dir = os.getenv("MODEL_MODULE_DIR") or str(_REPO_ROOT / "model")
sys.path.insert(0, _model_module_dir)

from inference import FallDetector  # noqa: E402

_UTHAR_TO_PRODUCT: dict[str, str] = {
    "bed": "lying",
    "fall": "fall",
    "pickup": "transition",
    "run": "walking",
    "sitdown": "transition",
    "standup": "transition",
    "walk": "walking",
}


class DetectionService:
    def __init__(self):
        self._detector: FallDetector | None = None

    @property
    def model_loaded(self) -> bool:
        return self._detector is not None

    def load(self) -> None:
        model_path_env = os.getenv("MODEL_PATH")
        if model_path_env:
            export_dir = Path(model_path_env).parent
        else:
            export_dir = Path(_model_module_dir) / "exports"
        try:
            self._detector = FallDetector(export_dir=export_dir)
            logger.info("[detection] FallDetector loaded from %s", export_dir)
        except Exception as exc:
            logger.warning(
                "[detection] Model not loaded (%s). "
                "Replay and live inference will be unavailable until the model is present.",
                exc,
            )

    def predict(self, window: np.ndarray) -> tuple[str, float]:
        """Run inference on a raw CSI window (250, 90).

        Returns (product_class, confidence) where product_class is one of
        fall/lying/idle/transition/walking.
        """
        if self._detector is None:
            raise RuntimeError("Model not loaded — place cnn_lstm.pt in model/exports/ and restart.")
        pred = self._detector.predict(window)
        product_class = _UTHAR_TO_PRODUCT.get(pred.class_name, "idle")
        return product_class, pred.confidence


detection_service = DetectionService()
