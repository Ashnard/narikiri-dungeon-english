#!/bin/bash
# movie_rw.sh: how mGBA writes and reads a .mvl file.
set -e
SRC="$HOME/mgba/mGBA-src"
F="$SRC/src/platform/qt/Window.cpp"
echo "=== movie write/read functions"
grep -n 'Movie\|movie' "$F" | grep -iE 'write|read|save|load|fwrite|fread|zlib|deflate|inflate' | head -20
echo
echo "=== record layout"
grep -n 'MovieRecord\|struct.*Record' "$SRC/src/platform/qt/MoviePlayer.cpp" "$SRC/include/mgba/core/movie.h" 2>/dev/null | head -10
find "$SRC" -name 'MoviePlayer*' -o -name 'movie.h' | head
