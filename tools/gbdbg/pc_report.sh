#!/bin/bash
# pc_report.sh: PC/SP of the backup (before) state and the recorded states.
set -e
B=/path/to/repo
python3 "$B/tools/gbdbg/state_pc.py" \
  "$B/work/states/backup/topnd_en.ss1" \
  "$B/build/topnd_en.ss1" \
  "$B/build/topnd_en.ss5" \
  "$B/build/topnd_en.ss9"
