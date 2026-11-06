#!/bin/bash
# tracecopy.sh: stop at the display-list executor and single-step the copy, printing every instruction.
# This is the direct observation that settles the glyph source: how many bytes, from where, to where.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "drive 60"
  echo "at 15F8 8000000 1"
  echo "trace 40"
  echo "quit"
} | "$GBDBG" "$ROM"
