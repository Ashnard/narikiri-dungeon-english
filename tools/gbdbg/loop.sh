#!/bin/bash
# loop.sh: look at the loop the ROM is sitting in, to find out what it is waiting for.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 30"
  for a in 0x640 0x648 0x650 0x654 0x658 0x65C 0x660 0x670; do echo "dis $a"; done
  echo "regs"
  echo "read FFFF 1"     # IE
  echo "read FF0F 1"     # IF
  echo "quit"
} | "$GBDBG" "$ROM"
