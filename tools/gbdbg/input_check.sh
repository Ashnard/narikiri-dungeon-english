#!/bin/bash
# input_check.sh: does any button change what happens from boot?
#
# The earlier "input works" conclusion was based on A advancing the intro - but this game's intro advances on a timer, so
# that proved nothing. Comparing a no-input run against an A-held run at the same frame is the honest test.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
cd "$MGBA"
ROM="$REPO/build/topnd_en.gbc"

for mode in none a start; do
  case "$mode" in
    none)  extra="" ;;
    a)     extra="0:400:A" ;;
    start) extra="0:400:START" ;;
  esac
  LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$ROM" - 400 "/tmp/ic_$mode" $extra >/dev/null 2>&1 || true
  h=$(md5sum /tmp/ic_${mode}_0399.png | cut -d' ' -f1)
  echo "$mode: $h"
done
