#!/bin/bash
# videolog_fmt.sh: read mGBA's video-log format so the frames can be decoded without an emulator.
set -e
F="$HOME/mgba/mGBA-src/src/feature/video-logger.c"
echo "=== magic and header"
grep -n 'mVL\|magic\|HEADER\|struct VLS' "$F" | head -20
echo
echo "=== delta record layout"
sed -n '160,270p' "$F"
