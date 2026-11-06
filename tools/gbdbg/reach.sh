#!/bin/bash
# reach.sh: advance to the prologue dialogue and report what the PPU actually has in its tile maps.
# Usage: reach.sh [PRESSES] [SETTLE]
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
PRESSES="${1:-${PRESSES:-130}}"
SETTLE="${2:-${SETTLE:-90}}"

{
  echo "frames 400"
  for _ in $(seq 1 "$PRESSES"); do echo "press a"; done
  echo "frames $SETTLE"
  echo "regs"
  echo "fbstat"
  echo "tilemap 9800"
  echo "tilemap 9c00"
  echo "quit"
} | "$GBDBG" "$ROM"
