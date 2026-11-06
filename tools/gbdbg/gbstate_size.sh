#!/bin/bash
# gbstate_size.sh: figure out the exact savestate size the built GB core expects.
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== VFile helpers"
grep -n 'VFileFromMemory\|VFileFromConstMemory' "$SRC/include/mgba-util/vfs.h" | head -4
echo
echo "=== GB serialized state struct"
grep -n 'GBSerializedState\|SIZE' "$SRC/include/mgba/internal/gb/serialize.h" | head -20
echo
echo "=== the size function"
grep -n 'GBSerializedStateSize\|GBSerializeStateSize\|size_t GB' "$SRC/src/gb/serialize.c" | head -10
