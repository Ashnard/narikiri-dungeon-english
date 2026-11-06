#!/bin/bash
# probe.sh: drive the game to the prologue dialogue, dump the tile map, and save a screenshot.
# Runs entirely headless in WSL (binjgb core, no SDL, no window, no audio device).
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
OUT="$REPO/work/shots"

mkdir -p "$OUT"
{
  echo "frames 400"
  for _ in $(seq 1 "${PRESSES:-130}"); do echo "press a"; done
  echo "frames ${SETTLE:-120}"
  echo "shot $OUT/wsl_screen.pnm"
  echo "regs"
  echo "read 9800 32"
  echo "read 99C0 32"
  echo "quit"
} | "$GBDBG" "$ROM"
