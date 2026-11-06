#!/bin/bash
# thread_walk_test.sh: does the threaded runner reproduce the walk that real mGBA shows?
#
# Reference fact: real mGBA + build/topnd_en.ss1 + held Left walks the player out of the starting room into the Dio room,
# and the camera scrolls. This runs the same thing through mCoreThread and prints the camera so the two can be compared.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
cd "$MGBA"

gcc -O2 -I mGBA-src/include -o mgbarun_thread "$REPO/tools/gbdbg/mgbarun_thread.c" \
    -L build -lmgba -Wl,--allow-shlib-undefined -lm -lpthread 2>&1 | grep -v warning | head -8 || true
test -x mgbarun_thread || { echo "build failed"; exit 1; }

python3 "$REPO/tools/gbdbg/extract_state.py" "$REPO/build/topnd_en.ss1" /tmp/state.bin >/dev/null
mkdir -p /tmp/tw
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun_thread "$REPO/build/topnd_en.gbc" /tmp/state.bin 180 /tmp/tw/left 0:180:0x20 2>&1 | tail -4
ls /tmp/tw | wc -l
