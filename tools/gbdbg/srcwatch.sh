#!/bin/bash
# srcwatch.sh: catch the code that computes the glyph-copy SOURCE byte.
# The display-list record for the first character sits at 0xC74B..0xC74E (00 8E 1B 5D): dest 0x8E00, source 0x5D1B.
# Watching 0xC74E (the source low byte) names the instruction that turns the character code into a font address -
# which is the piece the earlier disassembly at bank5:40C1 did not explain.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "drive 60"
  echo "watchw C74E 600 auto 01"
  echo "quit"
} | "$GBDBG" "$ROM"
