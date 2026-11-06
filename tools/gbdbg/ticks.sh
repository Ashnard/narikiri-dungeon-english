#!/bin/bash
# ticks.sh: confirm emulator_run_until actually advances time between commands.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
{
  echo "ticks"
  for _ in 1 2 3; do echo "frames 10"; echo "ticks"; echo "regs"; done
  echo "quit"
} | "$GBDBG" "$ROM"
