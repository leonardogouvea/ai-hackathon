# /model — WiFall Watch

CSI data pipeline and fall detection model.

- Preprocessing: denoising, normalization, sliding window, PCA
- Training: CNN-LSTM on WiFi CSI time series (PyTorch + ROCm on AMD Instinct GPUs)
- Classes: `fall`, `lying`, `idle`, `transition`, `walking`
- Fallback if the CNN-LSTM doesn't converge: classic CSI features + Random Forest
- Outputs: exported model + standalone inference script, written to the shared Docker volume used by `/api`
- `train.Dockerfile` (#31): training image, `FROM rocm/pytorch:...` — see `/infra/README.md` for the build command and rationale
- `requirements-train.txt`: training-only Python deps (excludes `torch`/`torchvision`, which ship ROCm-linked in the base image)

See [#17](https://github.com/leonardogouvea/ai-hackathon/issues/17)–[#23](https://github.com/leonardogouvea/ai-hackathon/issues/23) for the task breakdown.

## Preprocessing pipeline (#19)

`model/preprocessing/` — run end-to-end with `python -m model.preprocessing.pipeline` from the
repo root (needs `data/raw/UT_HAR` downloaded first, see `data/download_dataset.sh`).

| Module | Responsibility |
|---|---|
| `labels.py` | `UT_HAR_LABELS` — the 7 activity classes, integer index → name (see `data/README.md` for how the mapping was confirmed) |
| `filters.py` | `hampel_filter` (denoising, adapted from [`niyelhassan/csi-fall-dsp`](https://github.com/niyelhassan/csi-fall-dsp), MIT) + `fit_normalizer`/`apply_normalizer` (per-channel z-score, fit on train only) |
| `windowing.py` | `sliding_window` — generic utility for cutting a continuous stream into fixed-size windows. Not applied to UT-HAR (it's pre-windowed by its source), but reused later by the live/replay inference path (#25/#29) |
| `features.py` | `fit_pca`/`apply_pca` — reduces the 90-channel (30 subcarriers × 3 antennas) axis via PCA, fit on train only |
| `pipeline.py` | Wires the above together and writes model-ready tensors to `data/processed/UT_HAR/` |

Real run against the downloaded UT-HAR data: PCA reduces 90 → 30 channels while retaining
**98.7% of the variance** — see `data/processed/UT_HAR/meta.json` after running the pipeline.

## CNN-LSTM model (#20)

`architecture.py` — `CNNLSTM`: two Conv1d+BatchNorm+MaxPool blocks (extracting local temporal
patterns per PCA channel) feeding a bidirectional LSTM, then a linear classifier on the final
timestep. `train.py` — training loop with per-epoch checkpointing to `--checkpoint-dir`
(default `model/checkpoints/`, gitignored) so an interrupted GPU session is cheap to resume.

```bash
# from repo root, after model/preprocessing/pipeline.py has run
python model/train.py --epochs 30
```

**Status: architecture + training script validated on CPU, not yet trained on the real AMD
GPU.** #20's acceptance criteria requires training on the AMD Instinct GPU via ROCm — that
needs #32 (GPU provisioning), which hasn't happened yet. What's validated here is that the code
runs correctly end-to-end and that the architecture converges well on this data — real numbers
from a 15-epoch CPU run (`torch 2.13.0+cpu`, ~3s/epoch on this dataset size):

```
best val_acc=0.9798
test accuracy=0.9600
              precision    recall  f1-score   support
         bed       1.00      0.91      0.95        66
        fall       0.96      0.96      0.96        45
      pickup       0.98      1.00      0.99       147
         run       0.89      1.00      0.94        50
     sitdown       0.98      0.98      0.98       121
     standup       0.89      0.85      0.87        40
        walk       0.90      0.87      0.89        31
```

Already clears the >85% accuracy bar from CPU alone, and `fall` — the safety-critical class —
sits at 96% precision/recall. The real GPU run (#32/#33) should only improve on this with more
epochs/tuning; the fallback (classic features + Random Forest) probably isn't needed, but is
still worth keeping as a documented option per the acceptance criteria given how little of the
hackathon clock is left.

**Open question, not resolved here:** the model trains on UT-HAR's native 7 classes (`bed, fall,
pickup, run, sitdown, standup, walk`), but `CLAUDE.md`'s product-level taxonomy is 5 classes
(`fall, lying, idle, transition, walking`). Rather than guess a lossy mapping (e.g. is `pickup`
a `transition` or `idle`?), this PR keeps the model's native 7-class output as-is. Collapsing it
to the 5 product classes is a decision for whoever wires up the alert engine (#28) or evaluation
charts (#21) — flagging it now so it doesn't get silently decided by accident.

## Reproducibility (#33)

- **Single documented command**: `python model/train.py` (from repo root, after the
  preprocessing pipeline has run) — no other manual steps.
- **Dependencies pinned**: `requirements-train.txt` pins exact versions (not just package
  names), matching what's actually been installed and run for the results above. Bump
  versions deliberately, don't drop the pins.
- **Checkpoints every epoch**: `train.py` saves `model/checkpoints/epoch_N.pt` (model +
  optimizer state + val accuracy) after every epoch, so an interrupted GPU session only loses
  progress since the last completed epoch, not the whole run.
- **Not yet verified on a genuinely clean instance** — only re-verified on this same dev
  machine after reinstalling from the pinned `requirements-train.txt`. The real test (a fresh
  AMD GPU instance, per #33's acceptance criteria) happens once #32 provisions one.
