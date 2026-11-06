#!/bin/bash
# catchglyph2.sh: reach the prologue the way that is known to work, then watch for the next glyph write.
# 0x99C2 gets box fill early, so the watch is armed only once the dialogue is on screen.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  for _ in $(seq 1 120); do
    echo "press a"
    echo "frames 20"
  done
  echo "tilemap 9800"
  echo "watchm 99C2 4000 a e0"
  echo "quit"
} | "$GBDBG" "$ROM"
