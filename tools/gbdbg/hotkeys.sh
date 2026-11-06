#!/bin/bash
# hotkeys.sh: what are mGBA's default save-state shortcuts?
set -e
SRC="$HOME/mgba/mGBA-src"
grep -rn 'Save state\|Load state\|F1\|Qt::Key_F1' "$SRC/src/platform/qt/Window.cpp" | grep -iE 'shortcut|key_f|saveState' | head -12
echo "--- action definitions"
grep -rn 'saveState\|loadState' "$SRC/src/platform/qt/Window.cpp" | grep -i 'setShortcut\|QKeySequence' | head -10
