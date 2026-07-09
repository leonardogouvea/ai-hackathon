"""WiFall Watch — prepare and validate demo scenario clips (#23).

Extracts two raw CSI windows from the UT-HAR test set and saves them as
replay clips for the dashboard demo buttons:

  real_fall.npy      — a confirmed fall event (label=1, model conf≥0.99)
  false_positive.npy — a fast sit-down that looks alarming but is NOT a fall
                       (label=4/sitdown, model still correct but lower conf)

Run from repo root:
    python data/scenarios/prepare_scenarios.py
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).parents[2] / "model"))
from architecture import CNNLSTM
from preprocessing.filters import fit_normalizer, apply_normalizer, hampel_filter
from preprocessing.features import fit_pca
from preprocessing.labels import UT_HAR_LABELS

RAW = Path("data/raw/UT_HAR/UT_HAR")
CHECKPOINT = Path("model/checkpoints/epoch_15.pt")
OUT_DIR = Path("data/scenarios")

# Indices chosen by scanning the full test set for the most representative samples
# (see selection rationale in data/scenarios/meta.json)
REAL_FALL_IDX = 66       # fall, conf=0.9998 — sharp transient + clear immobility tail
FALSE_POSITIVE_IDX = 245  # sitdown, conf=0.4812 — fast drop, most ambiguous non-fall


def load_model_and_preprocessor():
    x_tr = np.load(RAW / "data/X_train.csv")
    x_tr = hampel_filter(x_tr)
    mean, std = fit_normalizer(x_tr)
    x_tr_n = apply_normalizer(x_tr, mean, std)
    pca = fit_pca(x_tr_n, n_components=30)

    ckpt = torch.load(CHECKPOINT, map_location="cpu", weights_only=False)
    model = CNNLSTM(in_channels=30, num_classes=len(UT_HAR_LABELS))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    return model, mean, std, pca


def predict(model, mean, std, pca, window: np.ndarray):
    x = (window.astype(np.float64) - mean) / (std + 1e-8)
    x_pca = pca.transform(x).astype(np.float32)
    t = torch.from_numpy(x_pca).unsqueeze(0)
    with torch.no_grad():
        probs = torch.softmax(model(t), dim=-1)
    idx = int(probs.argmax())
    return UT_HAR_LABELS[idx], float(probs[0, idx]), {l: round(float(probs[0, i]), 4) for i, l in enumerate(UT_HAR_LABELS)}


def main():
    print("[scenarios] Loading model and preprocessing artifacts...")
    model, mean, std, pca = load_model_and_preprocessor()

    x_test = np.load(RAW / "data/X_test.csv")
    y_test = np.load(RAW / "label/y_test.csv").astype(int)

    scenarios = {
        "real_fall": {
            "index": REAL_FALL_IDX,
            "true_label": UT_HAR_LABELS[y_test[REAL_FALL_IDX]],
            "description": "Confirmed fall: sharp CSI transient followed by extended immobility.",
            "expected_decision": "ALERT",
        },
        "false_positive": {
            "index": FALSE_POSITIVE_IDX,
            "true_label": UT_HAR_LABELS[y_test[FALSE_POSITIVE_IDX]],
            "description": "Fast sit-down that mimics a fall signal but is correctly classified as non-fall. Demonstrates the system not over-alerting.",
            "expected_decision": "IGNORE or OBSERVE",
        },
    }

    for name, info in scenarios.items():
        idx = info["index"]
        window = x_test[idx]
        pred_class, pred_conf, all_probs = predict(model, mean, std, pca, window)

        np.save(OUT_DIR / f"{name}.npy", window)

        info["predicted_class"] = pred_class
        info["predicted_confidence"] = round(pred_conf, 4)
        info["all_class_probabilities"] = all_probs
        info["shape"] = list(window.shape)
        info["validated"] = (
            pred_class == info["true_label"]
            if name == "false_positive"
            else pred_class == "fall"
        )

        status = "✓" if info["validated"] else "✗"
        print(
            f"[scenarios] {status} {name}: true={info['true_label']}  "
            f"pred={pred_class}  conf={pred_conf:.4f}"
        )

    assert scenarios["real_fall"]["validated"], "real_fall must be predicted as fall"
    assert scenarios["false_positive"]["validated"], "false_positive must NOT be predicted as fall"

    meta = {
        "source": "UT-HAR test set (xyanchen/WiFi-CSI-Sensing-Benchmark, MIT license)",
        "window_shape": [250, 90],
        "sampling_rate_hz": 100,
        "window_duration_s": 2.5,
        "scenarios": scenarios,
    }
    (OUT_DIR / "meta.json").write_text(json.dumps(meta, indent=2))
    print(f"[scenarios] meta.json written → {OUT_DIR}/")
    print("[scenarios] Done — both clips validated against the trained model.")


if __name__ == "__main__":
    main()
