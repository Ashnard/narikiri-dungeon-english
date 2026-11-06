#!/bin/bash
# qt_keys.sh: how does mGBA's Qt frontend deliver key state to the core?
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== setKeys in the Qt frontend"
grep -rn 'setKeys\|KeysSet\|mCoreThreadSetKeys' "$SRC/src/platform/qt" | head -12
echo
echo "=== the thread key path"
grep -rn -A 10 'mCoreThreadSetKeys' "$SRC/src/core/thread.c" | head -24
