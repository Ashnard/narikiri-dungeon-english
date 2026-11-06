#!/bin/bash
# pc_probe.sh: is the game actually executing, or spinning at one address?
#
# A missed keypress leaves the game running; a hang leaves the PC pinned. This prints the GB program counter (read
# through the internal GBCore struct) alongside the camera, which separates "input not delivered" from "game stuck".
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
cd "$MGBA"
gcc -O2 -I mGBA-src/include -o mgbarun "$REPO/tools/gbdbg/mgbarun.c" -L build -lmgba \
    -Wl,--allow-shlib-undefined -lm 2>&1 | grep -v warning | head -5 || true

if [ "${1:-}" = "boot" ]; then
  python3 -c "pass"
  echo "=== from boot"
  LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" - 181 /tmp/pcb 2>&1 \
    | grep -E 'pc:' | awk 'NR==1||NR==10||NR==19'
else
  python3 "$REPO/tools/gbdbg/extract_state.py" "$REPO/build/topnd_en.ss1" /tmp/state.bin >/dev/null
  echo "=== ss1, LEFT held"
  LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 181 /tmp/pcs 0:181:0x20 2>&1 \
    | grep -E 'pc:' | awk 'NR==1||NR==10||NR==19'
fi
