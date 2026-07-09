# /data

CSI dataset documentation and (gitignored) raw/processed data. Written for
[#17](https://github.com/leonardogouvea/ai-hackathon/issues/17).

## Candidates evaluated

| Dataset | Labeled falls? | Sampling / hardware | License / access | Format | Verdict |
|---|---|---|---|---|---|
| **UT-HAR** | ✅ yes — `fall` is one of 7 activity classes (lie down, fall, pick up, run, sit down, stand up, walk) | Intel 5300 NIC, 30 subcarriers × 3 antennas, Linux 802.11n CSI Tool, 6 participants, 557 recordings | Original dump ([ermongroup/Wifi_Activity_Recognition](https://github.com/ermongroup/Wifi_Activity_Recognition)) is **GPL-3.0** — risky to depend on for an MIT-compliant submission. Same data is re-packaged as **MIT** by [xyanchen/WiFi-CSI-Sensing-Benchmark](https://github.com/xyanchen/WiFi-CSI-Sensing-Benchmark), no account/subscription needed | CSV (amplitude + phase columns, separate annotation files) | ✅ **Chosen** |
| **FallDeFi** | ✅ yes (fall-detection-specific dataset, original 2018 paper) | Commodity WiFi CSI amplitude | No public GitHub mirror or direct download found — data isn't distributed in a redistributable open repo, would require contacting the original authors | Unknown / not verifiable in the hackathon window | ❌ rejected — access friction too high for our timeline |
| **Widar 3.0** | ❌ no — gesture recognition (hand gestures), not fall detection | 258K gesture instances, 75 domains, commodity WiFi CSI/RSSI | Requires an **IEEE DataPort** account/subscription (free for IEEE members, but still a signup + access-request step) | Varies (raw BVP/CSI matrices) | ❌ rejected — wrong task (gestures, not falls) and gated access |

We also cross-checked against [`niyelhassan/csi-fall-dsp`](https://github.com/niyelhassan/csi-fall-dsp)
(MIT, DSP + SVM/RF/LSTM fall classifier) and [`hkevin01/wifi-radar`](https://github.com/hkevin01/wifi-radar)
(MIT, FSM-based live fall detector, needs OpenWrt/Atheros or Intel 5300 hardware) as reference
implementations — `csi-fall-dsp` already trains on UT-HAR, which independently confirms it's
usable for exactly our task.

## Decision

**UT-HAR**, sourced from the MIT-licensed [`xyanchen/WiFi-CSI-Sensing-Benchmark`](https://github.com/xyanchen/WiFi-CSI-Sensing-Benchmark)
mirror rather than the original GPL-3.0 repo. Rationale:

- It's the only candidate with a `fall` label that's both freely downloadable *and* clear of any
  copyleft/gated-access licensing risk for our MIT submission.
- CSV format is simple to load directly into the preprocessing pipeline (#19) — no proprietary
  `.mat` parsing needed.
- Its other classes (`lie down`, `sit down`, `stand up`, `walk`, `pick up`, empty) map cleanly
  onto our target activity classes (`fall / lying / idle / transition / walking`).
- Already validated as fall-detection-suitable by an independent third-party project
  (`csi-fall-dsp`) using DSP + LSTM, which is architecturally close to our own CNN-LSTM plan.

**Known limitation to state honestly in the pitch:** UT-HAR was collected in a single indoor
office environment with 6 participants — this is the CSI environment-sensitivity issue already
called out in `CLAUDE.md` (a model trained here will degrade in a different room/home). We are
not claiming otherwise; the roadmap answer is per-home calibration (post-hackathon).

## Download

Data is **not** committed to git (`data/raw/` and `data/processed/` are in `.gitignore`) — every
environment (dev laptop, AMD GPU cloud instance) downloads it locally.

```bash
# from repo root
python3 -m pip install --quiet gdown
bash data/download_dataset.sh
```

This populates `data/raw/UT_HAR/UT_HAR/{data,label}/` — see the real format below.

**Status: downloaded and verified on 2026-07-09.** Installed a real Python 3.12 locally
(the dev machine only had the Windows Store stub before) to run `gdown`.

One correction versus the first draft of this doc: the source Google Drive **folder** also
contains `NTU-Fi_HAR.zip` (4.7GB) and `NTU-Fi-HumanID.zip` (2.8GB) — datasets we never evaluated
or chose — plus `Widardata.zip` (1.1GB), which we explicitly rejected (see comparison table
above). The first download attempt used `gdown --folder`, which pulled all four zips
(~9GB) before we caught it and killed the process. `data/download_dataset.sh` now fetches
`UT_HAR.zip` directly by its own Drive file ID, so re-running it only pulls the ~380MB we
actually need.

## Format reference (verified against the extracted files, not just the README)

The files are named `*.csv` but are actually **NumPy `.npy` binary arrays** (`np.load()` works
directly on them despite the extension — plain `csv.reader` will not).

- `data/X_{train,val,test}.csv` — float64 arrays, shape `(N, 250, 90)`: `N` samples, 250
  timesteps per sliding window, 90 features (30 subcarriers × 3 antennas, amplitude only — this
  benchmark mirror does not include the phase columns the original ermongroup dump has).
- `label/y_{train,val,test}.csv` — int64 arrays, shape `(N,)`, one label per sample, values `0-6`
  (7 classes, confirmed by class count).
- Split sizes: train `N=3977`, val `N=496`, test `N=500` (4973 total windows).
- Class distribution (train / val / test), by integer label:

  | Label | Train | Val | Test |
  |---|---|---|---|
  | 0 | 525 | 66 | 66 |
  | 1 | 354 | 44 | 45 |
  | 2 | 1172 | 146 | 147 |
  | 3 | 396 | 49 | 50 |
  | 4 | 967 | 121 | 121 |
  | 5 | 320 | 40 | 40 |
  | 6 | 243 | 30 | 31 |

  **Label→activity name mapping, confirmed via #19.** Neither this benchmark mirror's code nor
  its README states the integer encoding explicitly, but
  [`niyelhassan/csi-fall-dsp`](https://github.com/niyelhassan/csi-fall-dsp) — an independent
  project training on the same underlying UT-HAR collection — hardcodes
  `labels = ('bed', 'fall', 'pickup', 'run', 'sitdown', 'standup', 'walk')` consistently across
  three separate files (`dp_raw.py`, `dp_time.py`, `ml_lstm.py`). That's strong third-party
  evidence (not an official spec) that label `1 = fall`, so `model/preprocessing/labels.py`
  (#19) uses this mapping. Sanity-check it against the class counts above once #20's model
  starts training — if `fall` accuracy looks abnormal, re-verify this assumption first.

## Preprocessing output (#19)

`model/preprocessing/pipeline.py` reads this raw data, applies denoising (Hampel filter) +
per-channel z-score normalization (fit on train only) + PCA (90 → 30 channels, retains ~98.7%
variance), and writes model-ready tensors to `data/processed/UT_HAR/` (also gitignored). Run
it with `python -m model.preprocessing.pipeline` from the repo root. See `model/README.md` for
details.
