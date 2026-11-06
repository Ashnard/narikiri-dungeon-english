#!/bin/bash
# route_chest.sh: reproduce the PyBoy route in binjgb - prologue, walk to Dio's room, open a chest.
#
# The PyBoy harness boots first (`nd.boot` = 3200 frames of intro movie) and only then mashes A, 620 times, holding A for
# 6 frames and waiting 20. Skipping the initial 3200 frames is what made an earlier binjgb attempt fall through the title
# into the attract credits, so the sequence here mirrors PyBoy exactly.
#
# Usage: route_chest.sh [presses] [hold] [gap]
set -e
B=/path/to/repo
OUT="$B/work/chest"
mkdir -p "$OUT"
CMDS=/tmp/route.txt
: > "$CMDS"

PRESSES=${1:-620}
HOLD=${2:-6}
GAP=${3:-20}

echo 'frames 3200' >> "$CMDS"
echo "shot $OUT/h0_intro.ppm" >> "$CMDS"
for i in $(seq "$PRESSES"); do
  for j in $(seq "$HOLD"); do echo 'press a' >> "$CMDS"; done
  echo "frames $GAP" >> "$CMDS"
done
echo "shot $OUT/h1_after_mash.ppm" >> "$CMDS"
echo 'regs' >> "$CMDS"
echo 'quit' >> "$CMDS"

cd "$HOME"
./gbdbg "$B/build/topnd_en.gbc" < "$CMDS" 2>&1 | tail -3
