#!/bin/bash
# watchcol2.sh: start a fresh page, then watch the column counter while the engine types it.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
STATE="$REPO/work/shots/text.state"

{
  echo "load $STATE"
  echo "frames 30"
  echo "press a"
  echo "frames 40"
  echo "press a"
  echo "frames 3"
  echo "read C700 16"
  echo "watch C705 600000"
  echo "read C700 16"
  echo "quit"
} | "$GBDBG" "$ROM"
