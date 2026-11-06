#!/bin/bash
# bootcheck4.sh: boot the font-injected ROM and screenshot it, to prove the injection broke nothing.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/work/font4/topnd_font4.gbc"
OUT="$REPO/work/font4"

{
  echo "frames 600"
  echo "drive 60"
  echo "shot $OUT/inject_check.pnm"
  echo "quit"
} | "$GBDBG" "$ROM"
