#!/bin/bash
# watchtext.sh: from the saved dialogue state, catch the instruction that writes the first text cell.
# The map write is the text blitter; from its PC the glyph-drawing code can be read out with `dis`.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
STATE="$REPO/work/shots/text.state"

{
  echo "load $STATE"
  echo "regs"
  echo "read 9800 4"
  # kick the next page, then watch the first glyph cell of line 1 (0x9800 + 14*32 + 2 = 0x99C2)
  echo "press a"
  echo "frames 1"
  echo "watch 99C2 2000000"
  echo "regs"
  echo "quit"
} | "$GBDBG" "$ROM"
