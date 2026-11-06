#!/bin/bash
# scroll_sweep.sh: which single key bit scrolls the map?
#
# Facing changes are ambiguous (the sprite can turn without moving). The map scroll registers SCX/SCY are not: if a
# direction is being delivered and the player walks, they must change. This sweeps every bit and prints the scroll
# values at several points, so "input is held correctly" can be judged from the game's own camera.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="${1:-$REPO/build/topnd_en.ss1}"
cd "$MGBA"
python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

for b in 0 1 2 3 4 5 6 7; do
  mask=$(printf '0x%02x' $((1 << b)))
  line=$(LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 121 "/tmp/ss$b" "0:121:$mask" 2>&1 \
    | grep 'scx=' | awk 'NR==1 || NR==7 || NR==13 {printf "%s ", $0}')
  echo "bit $b $mask : $line" | sed -E 's/frame [0-9]+ -> [^ ]+ \([^)]*\)//g'
done
