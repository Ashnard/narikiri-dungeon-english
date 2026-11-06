#!/bin/bash
# movie_kinds.sh: does mGBA record INPUT movies, or only video logs?
#
# This matters for bisecting builds: a video log is a picture of the screen (no keypresses, so it cannot be replayed
# against a different ROM), while an input movie could be replayed automatically against every candidate build.
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== files with movie in the name"
find "$SRC/src" "$SRC/include" -iname '*movie*' -o -iname '*Movie*' | head
echo
echo "=== grep for an input recorder (mMovie / MovieRecord / MoviePlayer)"
grep -rln 'mMovie\|MovieRecord\|MoviePlayer\|movieRecord\|recordMovie' "$SRC/src" "$SRC/include" 2>/dev/null | head -10
echo
echo "=== Qt menu/actions mentioning movie"
grep -rn -i 'movie' "$SRC/src/platform/qt/Window.cpp" | head -10
