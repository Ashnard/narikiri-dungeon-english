#!/bin/bash
# find_movie.sh: locate whatever implements the .mvl format in the mGBA tree.
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== files mentioning mvl or MoviePlayer"
grep -rln 'mvl\|MoviePlayer\|MovieRecord' "$SRC/src" "$SRC/include" "$SRC/doc" 2>/dev/null | head -12
echo
echo "=== any movie headers"
find "$SRC" -iname '*movie*' | head -12
