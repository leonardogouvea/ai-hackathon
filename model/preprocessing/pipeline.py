"""End-to-end CSI preprocessing pipeline (#19).

Loads the raw UT-HAR arrays (data/raw/UT_HAR/UT_HAR), applies denoising
(Hampel filter) + normalization (z-score, fit on train only) + PCA
(fit on train only), and writes model-ready tensors to data/processed/UT_HAR.

Also demonstrates the sliding-window utility (windowing.py) on a real
sample, even though this dataset arrives pre-windowed — see windowing.py
for why.

Usage (from repo root):
    python -m model.preprocessing.pipeline
"""
import json
from pathlib import Path

import numpy as np

from model.preprocessing.features import apply_pca, fit_pca
from model.preprocessing.filters import apply_normalizer, fit_normalizer, hampel_filter
from model.preprocessing.labels import UT_HAR_LABELS
from model.preprocessing.windowing import sliding_window

RAW_DIR = Path("data/raw/UT_HAR/UT_HAR")
PROCESSED_DIR = Path("data/processed/UT_HAR")
PCA_COMPONENTS = 30  # 90 channels -> 30, kept configurable for #20's evaluation


def load_split(split: str) -> tuple[np.ndarray, np.ndarray]:
    x = np.load(RAW_DIR / "data" / f"X_{split}.csv")
    y = np.load(RAW_DIR / "label" / f"y_{split}.csv")
    return x, y


def demo_sliding_window(x_train: np.ndarray) -> None:
    """Prove the windowing utility works on a real sample before it's needed
    live (#25/#29) — re-slice one real (250, 90) window into smaller ones."""
    sample = x_train[0]  # shape (250, 90)
    sub_windows = sliding_window(sample, win_len=100, step=50)
    print(
        f"[windowing] re-sliced one real sample {sample.shape} into "
        f"{sub_windows.shape[0]} windows of shape {sub_windows.shape[1:]}"
    )


def main() -> None:
    x_train, y_train = load_split("train")
    x_val, y_val = load_split("val")
    x_test, y_test = load_split("test")
    print(f"[load] train={x_train.shape} val={x_val.shape} test={x_test.shape}")
    print(f"[labels] {UT_HAR_LABELS}")

    demo_sliding_window(x_train)

    x_train = hampel_filter(x_train)
    x_val = hampel_filter(x_val)
    x_test = hampel_filter(x_test)
    print("[denoise] Hampel filter applied to all splits")

    mean, std = fit_normalizer(x_train)
    x_train = apply_normalizer(x_train, mean, std)
    x_val = apply_normalizer(x_val, mean, std)
    x_test = apply_normalizer(x_test, mean, std)
    print(f"[normalize] fit on train only, mean/std shape={mean.shape}")

    pca = fit_pca(x_train, n_components=PCA_COMPONENTS)
    x_train = apply_pca(x_train, pca)
    x_val = apply_pca(x_val, pca)
    x_test = apply_pca(x_test, pca)
    explained = float(np.sum(pca.explained_variance_ratio_))
    print(
        f"[pca] {90} -> {PCA_COMPONENTS} channels, "
        f"cumulative explained variance={explained:.4f}"
    )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    np.save(PROCESSED_DIR / "X_train.npy", x_train)
    np.save(PROCESSED_DIR / "X_val.npy", x_val)
    np.save(PROCESSED_DIR / "X_test.npy", x_test)
    np.save(PROCESSED_DIR / "y_train.npy", y_train)
    np.save(PROCESSED_DIR / "y_val.npy", y_val)
    np.save(PROCESSED_DIR / "y_test.npy", y_test)
    (PROCESSED_DIR / "meta.json").write_text(
        json.dumps(
            {
                "labels": list(UT_HAR_LABELS),
                "pca_components": PCA_COMPONENTS,
                "pca_explained_variance": explained,
                "shapes": {
                    "X_train": list(x_train.shape),
                    "X_val": list(x_val.shape),
                    "X_test": list(x_test.shape),
                },
            },
            indent=2,
        )
    )
    print(f"[save] wrote model-ready tensors to {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
