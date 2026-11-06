#!/bin/bash
# gb_setkeys2.sh: read _GBCoreSetKeys and the input update path.
set -e
SRC="$HOME/mgba/mGBA-src"
grep -n -A 12 '_GBCoreSetKeys' "$SRC/src/gb/core.c" | head -30
echo "=== GBInput* functions"
grep -n 'void GBInput\|GBInputUpdate\|GBInputReset' "$SRC/src/gb/input.c" | head -10
echo "=== input.c body around update"
sed -n '1,80p' "$SRC/src/gb/input.c"
