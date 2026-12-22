#!/bin/bash
# build_mgbawatch.sh: build the libmgba watchpoint harness.
#
# The binary is produced at $MGBA/mgbawatch (default ~/mgba/mgbawatch). It is a headless
# libmgba runner with a write/read watchpoint; see docs/re/watchpoints.md.
set -e
MGBA="${MGBA:-$HOME/mgba}"
REPO="${REPO:-$(cd "$(dirname "$0")/../.." && pwd)}"
gcc -O2 -DUSE_DEBUGGERS -I "$MGBA/mGBA-src/include" -I "$MGBA/mGBA-src/src" \
    -o "$MGBA/mgbawatch" "$REPO/tools/gbdbg/mgbawatch.c" \
    -L "$MGBA/build" -lmgba -lm
echo "built $MGBA/mgbawatch"
