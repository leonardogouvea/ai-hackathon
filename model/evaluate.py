"""WiFall Watch — generate evaluation charts for slides (#21).

Loads the best checkpoint by val_acc, runs inference on the preprocessed test set,
and saves three charts to docs/assets/:

  confusion_matrix.png   — 7×7 matrix for all UT-HAR classes
  per_class_metrics.png  — precision / recall / F1 per class (bar chart)
  val_accuracy_curve.png — validation accuracy across all saved checkpoints

Run from repo root (requires preprocessing pipeline to have run first):
    python model/evaluate.py
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

sys.path.insert(0, str(Path(__file__).parent))
from architecture import CNNLSTM
from preprocessing.labels import UT_HAR_LABELS

DATA_DIR = Path("data/processed/UT_HAR")
CKPT_DIR = Path("model/checkpoints")
OUT_DIR = Path("docs/assets")


def load_best_checkpoint() -> tuple[CNNLSTM, int, float]:
    best = max(
        CKPT_DIR.glob("epoch_*.pt"),
        key=lambda p: torch.load(p, map_location="cpu", weights_only=False)["val_acc"],
    )
    ckpt = torch.load(best, map_location="cpu", weights_only=False)
    print(f"[evaluate] Best checkpoint: {best.name}  val_acc={ckpt['val_acc']:.4f}")
    in_channels = np.load(DATA_DIR / "X_test.npy").shape[-1]
    model = CNNLSTM(in_channels=in_channels, num_classes=len(UT_HAR_LABELS))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    return model, ckpt["epoch"], ckpt["val_acc"]


def run_inference(model: CNNLSTM) -> tuple[np.ndarray, np.ndarray]:
    x = torch.from_numpy(np.load(DATA_DIR / "X_test.npy")).float()
    y = np.load(DATA_DIR / "y_test.npy")
    with torch.no_grad():
        preds = model(x).argmax(dim=1).numpy()
    return y, preds


def plot_confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray) -> None:
    cm = confusion_matrix(y_true, y_pred)
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(UT_HAR_LABELS)))
    ax.set_yticks(range(len(UT_HAR_LABELS)))
    ax.set_xticklabels(UT_HAR_LABELS, rotation=45, ha="right", fontsize=10)
    ax.set_yticklabels(UT_HAR_LABELS, fontsize=10)
    ax.set_xlabel("Predicted", fontsize=12)
    ax.set_ylabel("True", fontsize=12)
    ax.set_title("CNN-LSTM Confusion Matrix — UT-HAR Test Set", fontsize=13, fontweight="bold")
    for i in range(len(UT_HAR_LABELS)):
        for j in range(len(UT_HAR_LABELS)):
            val = cm[i, j]
            color = "white" if val > cm.max() * 0.5 else "black"
            ax.text(j, i, str(val), ha="center", va="center", fontsize=11, color=color, fontweight="bold")
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    plt.tight_layout()
    out = OUT_DIR / "confusion_matrix.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[evaluate] Saved: {out}")


def plot_per_class_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> None:
    precision = precision_score(y_true, y_pred, average=None, zero_division=0)
    recall = recall_score(y_true, y_pred, average=None, zero_division=0)
    f1 = f1_score(y_true, y_pred, average=None, zero_division=0)

    x = np.arange(len(UT_HAR_LABELS))
    width = 0.25
    fig, ax = plt.subplots(figsize=(10, 5))
    bars_p = ax.bar(x - width, precision, width, label="Precision", color="#4C72B0", alpha=0.9)
    bars_r = ax.bar(x, recall, width, label="Recall", color="#55A868", alpha=0.9)
    bars_f = ax.bar(x + width, f1, width, label="F1-score", color="#C44E52", alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(UT_HAR_LABELS, fontsize=11)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Score", fontsize=12)
    ax.set_title("CNN-LSTM Per-class Precision / Recall / F1 — UT-HAR Test Set", fontsize=13, fontweight="bold")
    ax.legend(fontsize=11)
    ax.axhline(0.85, color="gray", linestyle="--", linewidth=1, alpha=0.7)
    ax.text(len(UT_HAR_LABELS) - 0.5, 0.87, "85% target", color="gray", fontsize=9, ha="right")
    for bars in (bars_p, bars_r, bars_f):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.01, f"{h:.2f}",
                    ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    out = OUT_DIR / "per_class_metrics.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[evaluate] Saved: {out}")


def plot_val_accuracy_curve() -> None:
    epochs, val_accs = [], []
    for p in sorted(CKPT_DIR.glob("epoch_*.pt"), key=lambda x: int(x.stem.split("_")[1])):
        ckpt = torch.load(p, map_location="cpu", weights_only=False)
        epochs.append(ckpt["epoch"])
        val_accs.append(ckpt["val_acc"])

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(epochs, val_accs, marker="o", color="#4C72B0", linewidth=2, markersize=5)
    ax.axhline(0.85, color="gray", linestyle="--", linewidth=1, alpha=0.7)
    ax.text(epochs[-1], 0.87, "85% target", color="gray", fontsize=9, ha="right")
    ax.set_xlabel("Epoch", fontsize=12)
    ax.set_ylabel("Validation Accuracy", fontsize=12)
    ax.set_title("CNN-LSTM Training — Validation Accuracy per Epoch", fontsize=13, fontweight="bold")
    ax.set_ylim(0.6, 1.02)
    ax.set_xticks(epochs)
    best_e = epochs[val_accs.index(max(val_accs))]
    best_v = max(val_accs)
    ax.annotate(
        f"best: {best_v:.4f}",
        xy=(best_e, best_v),
        xytext=(best_e - 2, best_v - 0.06),
        arrowprops=dict(arrowstyle="->", color="#C44E52"),
        color="#C44E52",
        fontsize=10,
    )
    plt.tight_layout()
    out = OUT_DIR / "val_accuracy_curve.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[evaluate] Saved: {out}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    model, _, _ = load_best_checkpoint()
    y_true, y_pred = run_inference(model)

    print(classification_report(y_true, y_pred, target_names=UT_HAR_LABELS))

    plot_confusion_matrix(y_true, y_pred)
    plot_per_class_metrics(y_true, y_pred)
    plot_val_accuracy_curve()
    print("[evaluate] Done — 3 charts written to docs/assets/")


if __name__ == "__main__":
    main()
