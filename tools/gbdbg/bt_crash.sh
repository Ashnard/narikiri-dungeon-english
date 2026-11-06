#!/bin/bash
# bt_crash.sh: get a backtrace from the libmgba loadState crash.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
cd "$MGBA"
LD_LIBRARY_PATH="$MGBA/build" gdb -q -batch \
  -ex run -ex bt -ex 'info registers rip' \
  --args "$MGBA/mgbarun" "$REPO/build/topnd_en.gbc" /tmp/movie.state 5 /tmp/frame 2>&1 | tail -25
