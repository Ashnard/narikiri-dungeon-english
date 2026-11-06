#!/bin/bash
# api_decls.sh: print the exact libmgba declarations the harness needs.
set -e
H="$HOME/mgba/mGBA-src/include/mgba/core/core.h"
echo "=== vtable entries of interest"
grep -nE 'runFrame|setKeys|busRead8|rawRead8|videoBuffer|loadState|saveState|init\b' "$H" | head -30
echo
echo "=== state API signatures"
grep -nB2 -A6 'mCoreLoadState' "$H" | head -40
