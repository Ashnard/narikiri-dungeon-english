#!/bin/bash
# mgba_api.sh: list the core API that the harness needs, and confirm the headers are present.
set -e
MGBA="$HOME/mgba"
LIB="$MGBA/x/usr/lib/libmgba.so.0.10.5"

echo "=== mCore* exports"
nm -D "$LIB" | grep ' T ' | awk '{print $3}' | grep -E '^mCore' | sort

echo
echo "=== memory and key helpers"
nm -D "$LIB" | grep ' T ' | awk '{print $3}' | grep -E '^mCoreRawRead8$|^mCoreBusRead8$|^mCoreSetKeys$|^mCoreVideo|^mCoreRead|^mCoreLoadState|^mCoreSaveState|^mCoreRunFrame|^mCoreFind$|^mCoreLoadFile$|^mCoreInit$'

echo
echo "=== headers present?"
ls "$MGBA/mGBA/include/mgba/core/" 2>/dev/null | head -8 || echo "headers missing"
