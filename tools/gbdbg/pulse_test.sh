#!/bin/bash
# pulse_test.sh: same directions, but released every other frame.
#
# If an engine only latches a direction on a press edge, a continuously held key is ignored and the game looks frozen.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="${1:-$REPO/build/topnd_en.ss1}"
cd "$MGBA"
python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

for mask in 0x20 0x10 0x80 0x40; do
  echo "=== pulsed $mask"
  PULSE=1 LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$REPO/build/topnd_en.gbc" /tmp/state.bin 201 "/tmp/pl$mask" \
    "0:201:$mask" 2>&1 | grep 'scx=' | awk 'NR==1 || NR==11 || NR==21'
done
