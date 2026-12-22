#!/bin/bash
# deep.sh: give the ROM a long run and mixed input, then report whether anything ever gets drawn.
# The first watchpoint attempt assumed the game reached the prologue; it did not, so this measures that assumption.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
ROM="$REPO/build/topnd_en.gbc"
OUT="$REPO/work/shots"
mkdir -p "$OUT"

{
  echo "frames 600"
  echo "fbstat"
  echo "tilemap 9800"
  echo "tilemap 9c00"
  # 400 alternating A / START presses, settling 20 frames after each so pages can finish typing
  for _ in $(seq 1 200); do
    echo "press a"
    echo "frames 20"
    echo "press start"
    echo "frames 20"
  done
  echo "fbstat"
  echo "regs"
  echo "tilemap 9800"
  echo "tilemap 9c00"
  echo "shot $OUT/deep.pnm"
  echo "quit"
} | "$GBDBG" "$ROM"
