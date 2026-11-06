#!/bin/bash
# move_test.sh: does the player actually move, and in which direction?
#
# Rendering-only comparisons are not enough: a room with an idle sprite looks "changed" because of blinking. This runs
# the same state once per direction and leaves the frames where a Python pass can measure the sprite's displacement.
#
#   move_test.sh STATE [FRAMES]
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
STATE="${1:-$REPO/build/topnd_en.ss1}"
FRAMES="${2:-40}"
OUT=/path/to/repo/work/move
mkdir -p "$OUT"

python3 "$REPO/tools/gbdbg/extract_state.py" "$STATE" /tmp/state.bin >/dev/null

for dir in LEFT RIGHT UP DOWN; do
  LD_LIBRARY_PATH="$MGBA/build" "$MGBA/mgbarun" "$REPO/build/topnd_en.gbc" /tmp/state.bin \
      "$FRAMES" "$OUT/${dir}" "0:$FRAMES:$dir" >/dev/null 2>&1 || true
done

LD_LIBRARY_PATH="$MGBA/build" "$MGBA/mgbarun" "$REPO/build/topnd_en.gbc" /tmp/state.bin \
    "$FRAMES" "$OUT/NONE" >/dev/null 2>&1 || true
ls "$OUT" | head -3
