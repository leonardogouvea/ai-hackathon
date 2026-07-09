"""WiFall Watch — export the best checkpoint to TorchScript + preprocessing artifacts.

Usage (from repo root):
    python model/export.py

Writes to model/exports/:
    cnn_lstm.pt          TorchScript model (CPU-ready, no torch install quirks)
    normalizer.npz       per-channel mean and std fitted on train set
    pca.pkl              sklearn PCA object fitted on train set
    meta.json            labels, shapes, val_acc, latency
"""
import json
import pickle
import time
from pathlib import Path

import numpy as np
import torch

# run from repo root so relative imports work
import sys
sys.path.insert(0, str(Path(__file__).parent))

from architecture import CNNLSTM
from preprocessing.filters import fit_normalizer, apply_normalizer, hampel_filter
from preprocessing.features import fit_pca, apply_pca
from preprocessing.labels import UT_HAR_LABELS

RAW_DIR = Path("data/raw/UT_HAR/UT_HAR")
CHECKPOINT_DIR = Path("model/checkpoints")
EXPORT_DIR = Path("model/exports")
PCA_COMPONENTS = 30


def best_checkpoint(checkpoint_dir: Path) -> tuple[Path, float]:
    best_path, best_acc = None, 0.0
    for p in checkpoint_dir.glob("epoch_*.pt"):
        ckpt = torch.load(p, map_location="cpu", weights_only=False)
        if ckpt["val_acc"] > best_acc:
            best_acc = ckpt["val_acc"]
            best_path = p
    return best_path, best_acc


def main() -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    # --- Find and load best checkpoint ---
    ckpt_path, val_acc = best_checkpoint(CHECKPOINT_DIR)
    print(f"[export] best checkpoint: {ckpt_path.name}  val_acc={val_acc:.4f}")
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)

    in_channels = PCA_COMPONENTS
    num_classes = len(UT_HAR_LABELS)
    model = CNNLSTM(in_channels=in_channels, num_classes=num_classes)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    # --- Re-fit preprocessing on train data (deterministic) ---
    x_train = np.load(RAW_DIR / "data/X_train.csv")
    x_train = hampel_filter(x_train)
    mean, std = fit_normalizer(x_train)
    x_train_norm = apply_normalizer(x_train, mean, std)
    pca = fit_pca(x_train_norm, n_components=PCA_COMPONENTS)
    print(f"[export] normalizer and PCA re-fitted on {x_train.shape[0]} train samples")

    # --- Export TorchScript ---
    example = torch.zeros(1, 250, PCA_COMPONENTS)
    traced = torch.jit.trace(model, example)
    ts_path = EXPORT_DIR / "cnn_lstm.pt"
    traced.save(str(ts_path))
    print(f"[export] TorchScript saved → {ts_path}")

    # --- Save preprocessing artifacts ---
    np.savez(EXPORT_DIR / "normalizer.npz", mean=mean, std=std)
    with open(EXPORT_DIR / "pca.pkl", "wb") as f:
        pickle.dump(pca, f)
    print(f"[export] preprocessing artifacts saved → {EXPORT_DIR}")

    # --- Measure CPU inference latency ---
    dummy = torch.zeros(1, 250, PCA_COMPONENTS)
    loaded = torch.jit.load(str(ts_path))
    # warm-up
    for _ in range(5):
        loaded(dummy)
    times = []
    for _ in range(100):
        t0 = time.perf_counter()
        loaded(dummy)
        times.append((time.perf_counter() - t0) * 1000)
    latency_ms = float(np.mean(times))
    print(f"[export] CPU inference latency: {latency_ms:.2f} ms (mean over 100 runs)")

    # --- Write meta.json ---
    meta = {
        "labels": list(UT_HAR_LABELS),
        "fall_label_index": UT_HAR_LABELS.index("fall"),
        "pca_components": PCA_COMPONENTS,
        "input_shape": [1, 250, PCA_COMPONENTS],
        "val_acc": round(val_acc, 4),
        "checkpoint": ckpt_path.name,
        "cpu_latency_ms": round(latency_ms, 2),
    }
    (EXPORT_DIR / "meta.json").write_text(json.dumps(meta, indent=2))
    print(f"[export] meta.json written")
    print(f"\n{'='*50}")
    print(f"  Export complete → {EXPORT_DIR}/")
    print(f"  val_acc={val_acc:.4f}  latency={latency_ms:.2f}ms")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
