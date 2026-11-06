#!/bin/bash
# colwatch.sh: self-driving watch on the text engine's column counter (0xC705).
# WRAM reads are reliable, so this lands inside the routine that places a character - the place where the tile index and
# therefore the column advance are computed.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "watchw C705 600 auto 01"
  echo "quit"
} | "$GBDBG" "$ROM"
