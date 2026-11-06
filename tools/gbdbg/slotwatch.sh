#!/bin/bash
# slotwatch.sh: catch the instruction that advances the tile slot counter (0xC700).
# Page init sets 0xC700 from 0xC747; the increment per character is the last unknown, and it is the exact place a 4px
# advance (two glyphs sharing one tile) has to change.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "watchw C700 600 auto e1"
  echo "quit"
} | "$GBDBG" "$ROM"
