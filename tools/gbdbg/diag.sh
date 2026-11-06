#!/bin/bash
# diag.sh: check that the harness's memory reads actually reach the bus, and see what the game is doing.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "read 100 8"      # ROM entry point: should show 00 C3 ... (nop; jp)
  echo "read 104 8"      # Nintendo logo bytes
  echo "read FF44 1"     # LY
  echo "read FF40 1"     # LCDC
  echo "read C000 8"     # WRAM
  echo "dis 0x654"
  echo "dis 0x100"
  echo "frames 60"
  echo "read FF44 1"
  echo "read FF40 1"
  echo "regs"
  echo "quit"
} | "$GBDBG" "$ROM"
