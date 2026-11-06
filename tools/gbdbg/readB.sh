#!/bin/bash
# readB.sh: stop just before the font-address computation and read the registers through it.
# bank5:0x40D5..0x40E4 turns B into the source address (byte3 = (B&0xF0)+0x0B, byte4 = ((swap B)&0x0F)+0x59).
# Reading B here settles whether B is the character code, a font index, or something else - the earlier
# arithmetic could not reproduce the observed 0x5D1B, so guessing again would be pointless.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  echo "drive 60"
  echo "at 40D5 8000000 1"
  echo "trace 10"
  echo "quit"
} | "$GBDBG" "$ROM"
