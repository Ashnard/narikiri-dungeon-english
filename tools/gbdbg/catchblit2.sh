#!/bin/bash
# catchblit2.sh: two-pass tile-map watchpoint on the first glyph cell.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
STATE="$REPO/work/shots/text.state"

{
  echo "load $STATE"
  echo "frames 20"
  echo "watchm 99C2 400 a"
  echo "quit"
} | "$GBDBG" "$ROM"
