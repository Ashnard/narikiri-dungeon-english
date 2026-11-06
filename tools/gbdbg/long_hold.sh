#!/bin/bash
# long_hold.sh: hold one key bit for 200 frames and watch the sprite X over time.
#
# Turning on the spot changes the sprite tile, which is why the short sweep looked active but the player never moved.
# A long hold distinguishes "turns then walks" from "blocked".
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="${1:-$REPO/build/topnd_en.ss1}"
cd "$MGBA"
python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

for mask in 0x10 0x20; do
  echo "=== mask $mask"
  LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 201 "/tmp/h$mask" "0:201:$mask" 2>&1 \
    | grep -E '^frame (0|50|100|150|199) |^   sprites' | grep -A1 -E '^frame' | grep sprites
done
