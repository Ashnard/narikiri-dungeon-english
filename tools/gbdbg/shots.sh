#!/bin/bash
# shots.sh: capture a series of frames so we can see what binjgb actually renders.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
OUT="$REPO/work/shots"
mkdir -p "$OUT"

{
  for f in 60 180 400 700 1000; do
    echo "frames $f"
    echo "fbstat"
    echo "shot $OUT/f$f.pnm"
  done
  # then try START as well as A, in case the intro needs START to begin the game
  for _ in $(seq 1 40); do echo "press start"; done
  echo "frames 120"
  echo "shot $OUT/after_start.pnm"
  echo "fbstat"
  echo "quit"
} | "$GBDBG" "$ROM"
