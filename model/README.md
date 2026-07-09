# /model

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
