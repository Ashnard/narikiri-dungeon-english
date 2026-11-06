#!/bin/bash
# irq_trace.sh: interrupt and PPU state for a few frames after loading ss1.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
cd "$MGBA"
python3 "$REPO/tools/gbdbg/extract_state.py" "$REPO/build/topnd_en.ss1" /tmp/state.bin >/dev/null
JOYP_TEST=1 LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 1 /tmp/j1 2>&1
