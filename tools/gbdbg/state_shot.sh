#!/bin/bash
# state_shot.sh: extract an mGBA state and render frames from it headlessly.
#
#   state_shot.sh STATE [FRAMES] [extra mgbarun args...]
# e.g. state_shot.sh build/topnd_en.ss1 120 0:60:LEFT
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
STATE="$1"
FRAMES="${2:-30}"
TAG="$(basename "$STATE" | tr '.' '_')"
OUT="${OUT:-/tmp/shots}"
mkdir -p "$OUT"
shift 2 2>/dev/null || true

python3 "$REPO/tools/gbdbg/extract_state.py" "$STATE" /tmp/state.bin
LD_LIBRARY_PATH="$MGBA/build" "$MGBA/mgbarun" \
  "${ROM:-$REPO/build/topnd_en.gbc}" /tmp/state.bin "$FRAMES" "$OUT/$TAG" "$@" 2>&1 | grep -vE '^GB I/O' || true
echo "shots in $OUT"
