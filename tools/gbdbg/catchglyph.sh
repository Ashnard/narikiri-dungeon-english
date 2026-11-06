#!/bin/bash
# catchglyph.sh: catch the write that puts a GLYPH tile into the first text cell, and print the callers.
# minval 0xE0 filters out the box fill (border/blank tiles) so only the glyph placement is reported.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "watchm 99C2 3000 a e0"
  echo "quit"
} | "$GBDBG" "$ROM"
