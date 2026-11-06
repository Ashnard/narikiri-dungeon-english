#!/bin/bash
# vl_corefind.sh: how is mVideoLogCoreFind meant to be used?
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== declaration"
grep -rn 'mVideoLogCoreFind\|mVideoLogIsCompatible\|mVideoLogContextLoad' "$SRC/include" | head -6
echo
echo "=== usage in frontends"
grep -rn 'mVideoLogCoreFind\|GBVideoLogPlayerCreate' "$SRC/src/platform" | head -10
echo
echo "=== implementation"
grep -n -A 20 'mCore\* mVideoLogCoreFind' "$SRC/src/feature/video-logger.c" | head -30
