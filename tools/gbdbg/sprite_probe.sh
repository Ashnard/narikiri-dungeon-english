#!/bin/bash
# sprite_probe.sh: is the player sprite actually moving?
#
# The background animates, so comparing frames cannot answer this. OAM (0xFE00) holds sprite y/x, so running the same
# state with and without a direction held and comparing sprite positions is the direct test of whether input reaches
# the game.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="$REPO/build/topnd_en.ss1"

cd "$MGBA"
gcc -O2 -I mGBA-src/include -o mgbarun "$REPO/tools/gbdbg/mgbarun.c" -L build -lmgba \
    -Wl,--allow-shlib-undefined -lm 2>&1 | grep -v warning | head -3 || true

python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

echo "=== no input"
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 61 /tmp/noin 2>&1 \
  | grep -E '^frame (0|30|60) |^   sprites' | head -8

echo "=== holding LEFT"
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 61 /tmp/left 0:61:LEFT 2>&1 \
  | grep -E '^frame (0|30|60) |^   sprites' | head -8
