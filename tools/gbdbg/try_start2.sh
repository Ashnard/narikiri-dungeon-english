#!/bin/bash
# try_start2.sh: after Start, let the game run longer and see where it lands.
set -e
B=/path/to/repo
OUT="$B/work/chest"
cd "$HOME"
{
  echo 'frames 3200'
  for i in $(seq 6); do echo 'press start'; done
  echo 'frames 600'
  echo "shot $OUT/s2_long.ppm"
  echo 'regs'
  echo 'quit'
} > /tmp/start2.txt
./gbdbg "$B/build/topnd_en.gbc" < /tmp/start2.txt 2>&1 | tail -3
