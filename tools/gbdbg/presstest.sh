#!/bin/bash
# presstest.sh: does an injected button press actually reach the game?
# Loads the dialogue state, screenshots, presses A, screenshots again. If the two frames differ the press works.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
STATE="$REPO/work/shots/text.state"
OUT="$REPO/work/shots"

{
  echo "load $STATE"
  echo "frames 10"
  echo "shot $OUT/before_a.pnm"
  echo "dis 0x7073"
  echo "regs"
  for _ in $(seq 1 6); do echo "press a"; echo "frames 30"; done
  echo "shot $OUT/after_a.pnm"
  echo "regs"
  echo "quit"
} | "$GBDBG" "$ROM"
