#!/bin/bash
# catchfirst.sh: from a fresh boot, watch the first glyph cell until text is drawn for the first time.
# 0x99C2 starts as 0x00 and becomes a glyph, so the very first change is the blitter.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "watchm 99C2 3000 a"
  echo "quit"
} | "$GBDBG" "$ROM"
