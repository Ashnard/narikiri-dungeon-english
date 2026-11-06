#!/bin/bash
# oam_compare.sh: compare every sprite between a no-input run and a direction-held run.
#
# Assuming the player was in OAM slots 0-1 was unverified. This dumps all 40 entries for both runs at the same frames and
# prints them side by side, so a moving sprite is visible wherever it lives.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="${1:-$REPO/build/topnd_en.ss1}"
MASK="${2:-0x20}"
cd "$MGBA"
python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 121 /tmp/oa_none 2>&1 \
  | grep 'oam:' > /tmp/oam_none.txt
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 121 /tmp/oa_key "0:121:$MASK" 2>&1 \
  | grep 'oam:' > /tmp/oam_key.txt

echo "=== no input"
sed -n '1p;7p;13p' /tmp/oam_none.txt
echo "=== mask $MASK"
sed -n '1p;7p;13p' /tmp/oam_key.txt
