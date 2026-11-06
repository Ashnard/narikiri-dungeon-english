#!/bin/bash
# watchcol.sh: catch the instruction that updates the text engine's column counter.
# VRAM cannot be read reliably mid-frame (raw reads return 0xFF while the PPU owns it), so watch WRAM instead:
# 0xC705 is the column counter that the wrap check reads, and it is written once per placed character.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
STATE="$REPO/work/shots/text.state"

{
  echo "load $STATE"
  echo "press a"
  echo "frames 1"
  echo "watch C705 300000"
  echo "quit"
} | "$GBDBG" "$ROM"
