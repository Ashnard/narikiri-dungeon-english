#!/bin/bash
# bit_sweep.sh: find which key bit actually moves the player.
#
# Input clearly never reached the game (a no-input run and an A-held run from boot produced identical frames), and
# _readKeys suggests the direction nibble may not be where the GBKey enum implies. Rather than reason about it further,
# press each single bit on a state that should be movable and read back the sprite X from OAM.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="${1:-$REPO/build/topnd_en.ss1}"
cd "$MGBA"
gcc -O2 -I mGBA-src/include -o mgbarun "$REPO/tools/gbdbg/mgbarun.c" -L build -lmgba \
    -Wl,--allow-shlib-undefined -lm 2>&1 | grep -v warning | head -3 || true
python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

echo "bit  mask  sprite-x at frame 40"
for b in 0 1 2 3 4 5 6 7; do
  mask=$(printf '0x%02x' $((1 << b)))
  LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 41 "/tmp/b$b" "0:41:$mask" 2>&1 \
    | grep '^   sprites' | tail -1 | sed "s/^/bit $b $mask /"
done
