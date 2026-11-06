#!/bin/bash
# how_debug.sh: how is binjgb's debug API built, and can gbdbg see struct Emulator?
set -e
echo "=== emulator-debug.c includes"
grep -n '#include' "$HOME/binjgb/src/emulator-debug.c" | head -10
echo "=== CMakeLists mentions"
grep -n 'emulator-debug\|GB_DEBUG' "$HOME/binjgb/src/CMakeLists.txt" 2>/dev/null | head -10 || true
grep -rn 'GB_DEBUG' "$HOME/binjgb/src/emulator.h" | head -5 || true
echo "=== struct Emulator opening lines"
sed -n '700,720p' "$HOME/binjgb/src/emulator.c"
