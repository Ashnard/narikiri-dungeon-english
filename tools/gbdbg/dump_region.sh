#!/bin/bash
# dump_region.sh: print a WRAM range from the backup (before) state and the recorded (stuck) state.
set -e
B=/path/to/repo
python3 "$B/tools/gbdbg/dump_wram_range.py" "$1" "$2" \
  "$B/work/states/backup/topnd_en.ss1" \
  "$B/build/topnd_en.ss1"
