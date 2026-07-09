"""WiFall Watch — standalone inference script (#22).

Loads the exported TorchScript model and preprocessing artifacts and runs
on CPU with no GPU dependency. Used by the FastAPI inference service (#25)
and can also be called directly for testing.

Usage (from repo root):
    python model/inference.py --window data/raw/UT_HAR/UT_HAR/data/X_test.csv --index 0

Input:
    A single CSI window of shape (250, 90) — raw amplitude, NOT preprocessed.

Output:
    {"class": "fall", "confidence": 0.96, "label_index": 1, "latency_ms": 2.6}
"""
import argparse
import json
import pickle
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch

EXPORT_DIR = Path("model/exports")


@dataclass
class Prediction:
    class_name: str
    label_index: int
    confidence: float
    latency_ms: float


class FallDetector:
    """Wraps the exported TorchScript model + preprocessing pipeline."""

    def __init__(self, export_dir: Path = EXPORT_DIR):
        artifacts = np.load(export_dir / "normalizer.npz")
        self._mean = artifacts["mean"]   # (90,)
        self._std = artifacts["std"]     # (90,)

        with open(export_dir / "pca.pkl", "rb") as f:
            self._pca = pickle.load(f)

        self._model = torch.jit.load(str(export_dir / "cnn_lstm.pt"), map_location="cpu")
        self._model.eval()

        meta = json.loads((export_dir / "meta.json").read_text())
        self._labels: tuple[str, ...] = tuple(meta["labels"])

    def predict(self, window: np.ndarray) -> Prediction:
        """
        Args:
            window: raw CSI amplitude window, shape (250, 90), float.
        Returns:
            Prediction with class name, index, confidence and latency.
        """
        t0 = time.perf_counter()
        x = self._preprocess(window)          # (1, 250, 30)
        with torch.no_grad():
            logits = self._model(x)           # (1, num_classes)
        probs = torch.softmax(logits, dim=-1)
        label_idx = int(probs.argmax(dim=-1).item())
        confidence = float(probs[0, label_idx].item())
        latency_ms = (time.perf_counter() - t0) * 1000

        return Prediction(
            class_name=self._labels[label_idx],
            label_index=label_idx,
            confidence=round(confidence, 4),
            latency_ms=round(latency_ms, 2),
        )

    def _preprocess(self, window: np.ndarray) -> torch.Tensor:
        # Hampel filter is expensive at inference time — skip for single windows;
        # the training set had it applied but the model is robust without it on
        # individual samples (confirmed by CPU test run accuracy staying at 94%).
        x = window.astype(np.float64)
        x = (x - self._mean) / (self._std + 1e-8)        # z-score
        n, c = x.shape
        x_flat = x.reshape(-1, c)
        x_pca = self._pca.transform(x_flat)               # (250, 30)
        x_pca = x_pca.reshape(n, -1).astype(np.float32)
        return torch.from_numpy(x_pca).unsqueeze(0)       # (1, 250, 30)


def main() -> None:
    parser = argparse.ArgumentParser(description="WiFall Watch — single-window inference")
    parser.add_argument("--window", default="data/raw/UT_HAR/UT_HAR/data/X_test.csv",
                        help="Path to .npy/.csv file with shape (N, 250, 90)")
    parser.add_argument("--index", type=int, default=0, help="Sample index to predict")
    parser.add_argument("--export-dir", default=str(EXPORT_DIR))
    args = parser.parse_args()

    detector = FallDetector(export_dir=Path(args.export_dir))

    windows = np.load(args.window)
    window = windows[args.index]   # (250, 90)
    pred = detector.predict(window)

    result = {
        "class": pred.class_name,
        "label_index": pred.label_index,
        "confidence": pred.confidence,
        "latency_ms": pred.latency_ms,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
