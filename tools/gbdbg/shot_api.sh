#!/bin/bash
# shot_api.sh: signatures for the core's own screenshot and VFile API.
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== screenshot"
grep -n 'mCoreTakeScreenshot' "$SRC/include/mgba/core/core.h"
echo
echo "=== VFile open + flags"
grep -n 'VFileOpen\|VFS_WRITE\|VFS_READ' "$SRC/include/mgba-util/vfs.h" | head -8
