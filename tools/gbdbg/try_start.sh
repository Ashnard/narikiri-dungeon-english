#!/bin/bash
# try_start.sh: does Start at the title begin the game?
set -e
B=/path/to/repo
OUT="$B/work/chest"
cd "$HOME"
{
  echo 'frames 3200'
  echo "shot $OUT/s0_title.ppm"
  for i in $(seq 6); do echo 'press start'; done
  echo 'frames 120'
  echo "shot $OUT/s1_after_start.ppm"
  echo 'regs'
  echo 'quit'
} > /tmp/start.txt
./gbdbg "$B/build/topnd_en.gbc" < /tmp/start.txt 2>&1 | tail -3
