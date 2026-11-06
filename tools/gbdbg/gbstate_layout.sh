#!/bin/bash
# gbstate_layout.sh: field order of mGBA's GB savestate, so WRAM can be located inside it.
set -e
sed -n '294,340p' "$HOME/mgba/mGBA-src/include/mgba/internal/gb/serialize.h"
echo "..."
sed -n '440,495p' "$HOME/mgba/mGBA-src/include/mgba/internal/gb/serialize.h"
