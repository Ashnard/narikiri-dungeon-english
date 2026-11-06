#!/bin/bash
# glyphwatch2.sh: self-driving watch. "auto" alternates A and START so the watch walks the game to the dialogue by
# itself, then reports the instruction that puts a glyph tile (>= 0xE0) into the first text cell.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "watchm 99C2 600 auto e0"
  echo "quit"
} | "$GBDBG" "$ROM"
