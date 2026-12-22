#!/bin/bash
# build_gbdbg.sh: rebuild the binjgb-based debugger harness in WSL.
#
# The harness gives true instruction-level watchpoints (watchv/watchm/watchw report the PC that changed an address),
# which is what the remaining untranslated-string hunt needs.
#
# Key detail: `struct Emulator` is defined inside binjgb's emulator.c, which binjgb's emulator-debug.c includes at the end
# of its own file. So the debug API and the struct live in ONE translation unit and a separate gbdbg.c cannot see the
# struct ("invalid use of incomplete typedef Emulator"). A tiny wrapper that includes emulator-debug.c and then gbdbg.c
# puts them in the same unit, which is what this script builds.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)/gbdbg.c"
cp "$SRC" "$HOME/gbdbg.c"

cat > "$HOME/gbdbg_all.c" <<'EOF'
/* Single translation unit: binjgb's debug API (which #includes emulator.c, defining struct Emulator) followed by the
 * harness, so the harness can read e->state.reg and the other internal fields. */
#include "emulator-debug.c"
#include "gbdbg.c"
EOF

cd "$HOME"
gcc -O2 -I binjgb/src -o gbdbg gbdbg_all.c \
  binjgb/src/memory.c binjgb/src/common.c binjgb/src/joypad.c \
  -lm 2> "$HOME/gbdbg_build.log" || {
    echo "build failed; errors:"
    grep -E "error:|undefined reference" "$HOME/gbdbg_build.log" | head -20
    exit 1
}
ls -la "$HOME/gbdbg"
