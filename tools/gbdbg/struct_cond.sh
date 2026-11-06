#!/bin/bash
# struct_cond.sh: is GBSerializedState laid out conditionally at compile time?
set -e
H="$HOME/mgba/mGBA-src/include/mgba/internal/gb/serialize.h"
echo "=== preprocessor conditionals inside the struct region"
awk 'NR>=294 && NR<=520 && /#if|#else|#endif|#ifdef|#ifndef/' "$H"
echo
echo "=== model field and any SGB union"
grep -n 'model\|SGB\|union {' "$H" | head -20
