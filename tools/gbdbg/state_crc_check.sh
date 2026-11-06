#!/bin/bash
# state_crc_check.sh: how does mGBA validate a savestate's ROM, and can it be relaxed?
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== the 'different version' check"
grep -rn "different version" "$SRC/src" | head -5
echo
echo "=== the code around it"
grep -rn -B 6 -A 10 "different version" "$SRC/src/gb/core.c" | head -30
