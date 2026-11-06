#!/bin/bash
# timing_sweep.sh: press a direction starting at several different frames and compare where the transition lands.
#
# The reported bug is random, which for a deterministic emulator means it depends on *when* the input lands relative to
# the game's own frame timing. Same savestate, same button, different start frames - if the resulting room differs, the
# bug is reproduced and the room id is being read from something uninitialised or stale.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
STATE="${1:-$REPO/build/topnd_en.ss1}"
BUTTON="${2:-LEFT}"
OUT=/tmp/sweep
mkdir -p "$OUT"
rm -f "$OUT"/*.png

python3 "$REPO/tools/gbdbg/extract_state.py" "$STATE" /tmp/state.bin >/dev/null

for start in 0 4 8 12 16 20 24 28; do
  end=$((start + 70))
  LD_LIBRARY_PATH="$MGBA/build" "$MGBA/mgbarun" "$REPO/build/topnd_en.gbc" /tmp/state.bin \
      220 "$OUT/s$start" "$start:$end:$BUTTON" >/dev/null 2>&1 || true
  last=$(ls "$OUT/s${start}_"*.png | tail -1)
  h=$(md5sum "$last" | cut -d' ' -f1)
  echo "start=$start  final=$(basename "$last")  $h"
done
