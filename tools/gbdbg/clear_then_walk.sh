#!/bin/bash
# clear_then_walk.sh: dismiss any dialogue box, then hold a direction, and watch the sprite X.
#
# Turning on the spot works on these states but walking does not, which is what a dialogue box or a script lock looks
# like from the outside. Tapping A first (a few times) and then walking distinguishes the two.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="${1:-$REPO/build/topnd_en.ss1}"
cd "$MGBA"
python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

echo "--- A x5, then hold 0x10 for 120 frames"
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 200 /tmp/cw \
  "0:8:0x01" "10:18:0x01" "20:28:0x01" "30:38:0x01" "40:48:0x01" "60:180:0x10" 2>&1 \
  | grep -E '^frame (0|60|120|180|199) |^   sprites' | grep -A1 -E '^frame' | grep sprites
