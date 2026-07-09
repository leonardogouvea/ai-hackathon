#!/usr/bin/env bash
# Downloads the UT-HAR CSI dataset (MIT-licensed mirror) into data/raw/UT_HAR.
# See data/README.md for the dataset evaluation and rationale (#17).
#
# NOTE: the source Google Drive folder also contains NTU-Fi and Widar3.0 zips
# (~7.5GB combined) that we do NOT need. Fetch the UT_HAR.zip file directly by
# its own file ID rather than `gdown --folder` on the whole folder.
#
# Requires: python3 + gdown (pip install gdown)
set -euo pipefail

DEST="$(dirname "$0")/raw/UT_HAR"
UT_HAR_FILE_ID="1fEiI3nAoOsddR5qcJQXqz4ocM3aMAcwz"
EXPECTED_FILES=(
  "$DEST/UT_HAR/data/X_train.csv"
  "$DEST/UT_HAR/data/X_val.csv"
  "$DEST/UT_HAR/data/X_test.csv"
  "$DEST/UT_HAR/label/y_train.csv"
  "$DEST/UT_HAR/label/y_val.csv"
  "$DEST/UT_HAR/label/y_test.csv"
)

already_downloaded=true
for f in "${EXPECTED_FILES[@]}"; do
  [ -f "$f" ] || already_downloaded=false
done

if [ "$already_downloaded" = true ]; then
  echo "UT-HAR already present under $DEST/UT_HAR — skipping download. Delete that folder to force a re-download."
  exit 0
fi

if ! command -v gdown >/dev/null 2>&1; then
  echo "gdown not found. Install it with: python3 -m pip install gdown" >&2
  exit 1
fi

mkdir -p "$DEST"
echo "Downloading UT_HAR.zip into $DEST ..."
gdown "https://drive.google.com/uc?id=${UT_HAR_FILE_ID}" -O "$DEST/UT_HAR.zip"

echo "Extracting..."
unzip -q -o "$DEST/UT_HAR.zip" -d "$DEST"
rm "$DEST/UT_HAR.zip"

echo "Done. Data under $DEST/UT_HAR/{data,label}/ — see data/README.md for the format."
