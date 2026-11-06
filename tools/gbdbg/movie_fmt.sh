#!/bin/bash
# movie_fmt.sh: find mGBA's movie implementation and print the record layout.
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== movie sources"
find "$SRC/src" -name '*movie*' -o -name '*Movie*' | head
echo
echo "=== input record structure"
grep -rn "MovieLog\|struct MovieInput\|MOVIE_INPUT\|mvl" "$SRC/src/core/movie.c" 2>/dev/null | head -20
echo
echo "=== header constants"
grep -rnE '#define MOVIE_|enum.*Movie' "$SRC/include/mgba/core/movie.h" 2>/dev/null | head -20
