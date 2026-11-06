#!/bin/bash
# run_movie_state.sh: extract the savestate embedded in a .mvl and run it headless through libmgba.
#
#   run_movie_state.sh MOVIE [FRAMES] [extra mgbarun args...]
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
MOVIE="${1:-/path/to/workspace/work/debug2.mvl}"
FRAMES="${2:-360}"
ROM="${ROM:-$REPO/build/topnd_en.gbc}"
shift 2 2>/dev/null || true

# 1. extract the first zlib chunk (the savestate) from the movie
python3 - "$MOVIE" /tmp/movie.state <<'PY'
import sys, zlib
data = open(sys.argv[1], 'rb').read()
assert data[:4] == b'mVL\0', 'not an mGBA movie'
pos = 0x20
dec = zlib.decompressobj()
out = dec.decompress(data[pos:])
open(sys.argv[2], 'wb').write(out)
print(f'movie: state chunk {len(out)} bytes ->', sys.argv[2])
PY

# 2. build the runner once
if [ ! -x "$MGBA/mgbarun" ]; then
  # Link against the locally built core (build_mgba_core.sh), not the prebuilt deb: that one needs libavcodec.so.61,
  # which this release does not provide, so it cannot even be loaded here.
  gcc -O2 -I "$MGBA/mGBA-src/include" -o "$MGBA/mgbarun" \
      "$REPO/tools/gbdbg/mgbarun.c" \
      -L "$MGBA/build" -lmgba -Wl,--allow-shlib-undefined -lm 2>&1 \
      | grep -v 'warning:' | head -10 || true
fi
test -x "$MGBA/mgbarun" || { echo "build failed"; exit 1; }

mkdir -p "$REPO/work/movie"
LD_LIBRARY_PATH="$MGBA/build" "$MGBA/mgbarun" \
  "$ROM" /tmp/movie.state "$FRAMES" "/tmp/frame" "$@"
