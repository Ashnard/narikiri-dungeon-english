#!/bin/bash
# dir_sweep.sh: which direction actually crosses a room border from a savestate?
#
#   dir_sweep.sh STATE
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
STATE="${1:-$REPO/build/topnd_en.ss1}"
OUT=/tmp/dirs
mkdir -p "$OUT"; rm -f "$OUT"/*.png
python3 "$REPO/tools/gbdbg/extract_state.py" "$STATE" /tmp/state.bin >/dev/null

base=""
for dir in LEFT RIGHT UP DOWN; do
  dir2="$OUT/$dir"
  LD_LIBRARY_PATH="$MGBA/build" "$MGBA/mgbarun" "$REPO/build/topnd_en.gbc" /tmp/state.bin \
      260 "$dir2" "0:200:$dir" >/dev/null 2>&1 || true
  first=$(ls "$dir2"_0000.png)
  last=$(ls "$dir2"_0*.png | tail -1)
  h1=$(md5sum "$first" | cut -d' ' -f1)
  h2=$(md5sum "$last" | cut -d' ' -f1)
  # count how many distinct frames there were: a real transition changes many of them
  distinct=$(md5sum "$dir2"_*.png | cut -d' ' -f1 | sort -u | wc -l)
  echo "$dir: frames=$distinct  first=$h1 last=$h2"
done
