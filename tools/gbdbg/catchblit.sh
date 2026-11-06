#!/bin/bash
# catchblit.sh: press A to start typing, then watch the first glyph cell with VRAM-safe sampling.
# 0x99C2 = 0x9800 + 14*32 + 2, the first character of the upper dialogue line.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
STATE="$REPO/work/shots/text.state"

{
  echo "load $STATE"
  echo "frames 20"
  # watch with a key press first: the engine only types in response to input
  echo "watchv 99C2 3000000 a"
  echo "quit"
} | "$GBDBG" "$ROM"
