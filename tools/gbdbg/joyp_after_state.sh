#!/bin/bash
# joyp_after_state.sh: is setKeys still effective once a savestate has been loaded?
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
cd "$MGBA"
gcc -O2 -I mGBA-src/include -o mgbarun "$REPO/tools/gbdbg/mgbarun.c" -L build -lmgba \
    -Wl,--allow-shlib-undefined -lm 2>&1 | grep -v warning | head -5 || true
python3 "$REPO/tools/gbdbg/extract_state.py" "$REPO/build/topnd_en.ss1" /tmp/state.bin >/dev/null

echo "=== fresh core (no state)"
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" joyp 1 /tmp/j0 2>&1 | grep 'LEFT'

echo "=== after loadState"
JOYP_TEST=1 LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 1 /tmp/j1 2>&1 | grep -E 'LEFT|state loaded'
