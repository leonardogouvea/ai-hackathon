# UT-HAR activity labels, integer index -> name.
#
# Not directly documented by either UT-HAR source we use (the original ermongroup
# dump or the xyanchen/WiFi-CSI-Sensing-Benchmark mirror we download from — see
# data/README.md). Confirmed instead via an independent third-party project,
# niyelhassan/csi-fall-dsp, which trains on the same underlying UT-HAR collection
# and hardcodes this exact tuple (alphabetical order) in multiple files
# (dp_raw.py, dp_time.py, ml_lstm.py). Treat as strongly evidenced, not
# officially documented.
UT_HAR_LABELS = ("bed", "fall", "pickup", "run", "sitdown", "standup", "walk")

FALL_LABEL_INDEX = UT_HAR_LABELS.index("fall")  # 1
