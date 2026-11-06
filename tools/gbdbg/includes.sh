#!/bin/bash
# includes.sh: what does gbdbg.c include, and where is struct Emulator defined?
set -e
grep -n '#include' "$HOME/gbdbg.c"
echo "--- struct Emulator in binjgb"
grep -rn 'struct Emulator {' "$HOME/binjgb/src" | head -3
echo "--- is emulator.c included by gbdbg.c?"
grep -n 'emulator\.c' "$HOME/gbdbg.c" || echo "(no)"
