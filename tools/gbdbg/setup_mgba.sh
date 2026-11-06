#!/bin/bash
# setup_mgba.sh: prepare a headless libmgba harness in WSL.
#
# The shipped libmgba.deb cannot be installed with apt here (its Depends name ffmpeg sonames from Ubuntu oracular that
# this release does not provide), but extracting the package works and `ldd` shows no missing libraries, so the shared
# object can be used directly.
set -e
MGBA="$HOME/mgba"
cd "$MGBA"

echo "=== library"
ls -l x/usr/lib/libmgba.so.0.10.5

echo "=== core exports (a sample)"
nm -D x/usr/lib/libmgba.so.0.10.5 | grep ' T ' | awk '{print $3}' | grep -E '^mCore|^mInput|^GB' | sort | head -40

echo "=== headers"
if [ ! -d mGBA ]; then
  git clone --depth 1 --branch 0.10.5 https://github.com/mgba-emu/mgba.git mGBA 2>&1 | tail -2
fi
ls mGBA/include/mgba/core/ | head
