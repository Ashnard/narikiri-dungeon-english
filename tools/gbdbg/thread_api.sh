#!/bin/bash
# thread_api.sh: the mCoreThread API and how the Qt frontend drives it.
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== thread.h public API"
grep -nE '^(bool|void|struct|unsigned) |mCoreThread[A-Za-z]*\(' "$SRC/include/mgba/core/thread.h" | head -30
echo
echo "=== thread struct fields of interest"
grep -nE 'struct mCore\* core|struct mCoreCallbacks|bool (*|running|paused' "$SRC/include/mgba/core/thread.h" | head -20
echo
echo "=== how CoreController starts it"
grep -n 'mCoreThreadStart\|m_threadContext\.\|mCoreThreadStop' "$SRC/src/platform/qt/CoreController.cpp" | head -20
