#!/bin/bash
# dumpwram.sh: find WRAM that the text engine leaves untouched, for a pair-tile scratch area.
# Composing two 4px glyphs needs a scratch tile per pair; if the scratch lives in WRAM that is genuinely unused, the
# composition routine can be injected and CALLed for testing WITHOUT touching the display list, so rendering stays intact.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "drive 80"
  echo "read C700 96"
  echo "read D000 128"
  echo "read D080 128"
  echo "read DF00 256"
  echo "quit"
} | "$GBDBG" "$ROM"
