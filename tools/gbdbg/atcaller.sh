#!/bin/bash
# atcaller.sh: drive to the dialogue, then stop at the map writer and dump what feeds it.
# The 3-byte record at HL is (dest lo, dest hi, tile); the tile byte is what a narrower advance must change.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "drive 60"
  echo "at 4D1F 8000000 4"
  echo "quit"
} | "$GBDBG" "$ROM"
