#!/bin/bash
# builderwatch.sh: watch the tile byte of the first display-list record (buffer at 0xC74F, 3rd byte = tile index).
# When it becomes a glyph (>= 0xE0) the PC is the code that computes the tile index from the column.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "watchw C751 600 auto e0"
  echo "quit"
} | "$GBDBG" "$ROM"
