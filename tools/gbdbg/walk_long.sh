#!/bin/bash
# walk_long.sh: hold one direction for 300 frames and print sprite + camera at intervals.
#
# The player sits at the left edge of the room in ss1, so LEFT may simply be a wall. RIGHT and DOWN are the directions
# that can actually take a step, and the camera only moves once the player leaves the edge.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="${1:-$REPO/build/topnd_en.ss1}"
cd "$MGBA"
python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

for mask in 0x10 0x80 0x40; do
  echo "=== mask $mask"
  LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 301 "/tmp/w$mask" "0:301:$mask" 2>&1 \
    | grep -E 'scx=|sprites:' | awk 'NR%20==1'
done
