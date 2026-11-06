#!/bin/bash
# gb_setkeys.sh: how does the GB core consume core->setKeys?
set -e
SRC="$HOME/mgba/mGBA-src"
echo "=== GB core setKeys wiring"
grep -n 'setKeys' "$SRC/src/gb/core.c" "$SRC/src/gb/input.c" 2>/dev/null | head -10
echo
echo "=== GBInputUpdate / GBSetKeys"
grep -n -A 14 'void GBInputUpdate' "$SRC/src/gb/input.c" | head -24
echo
echo "=== how the SDL frontend feeds keys"
grep -n -B4 -A10 'setKeys' "$SRC/src/platform/sdl/main.c" | head -40
