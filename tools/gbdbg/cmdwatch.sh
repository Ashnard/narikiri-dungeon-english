#!/bin/bash
# cmdwatch.sh: stop at the display-list executor and dump the command headers.
# 0x15F8 is "copy COUNT bytes from (HL) to DE"; its header is (dest lo, dest hi, count, page). Seeing those during text
# drawing shows where the glyph bitmaps come from and where they land.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "drive 60"
  echo "at 15F8 8000000 10"
  echo "quit"
} | "$GBDBG" "$ROM"
