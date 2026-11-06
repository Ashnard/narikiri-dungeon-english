#!/bin/bash
# video_api.sh: how to get pixels out of libmgba.
set -e
H="$HOME/mgba/mGBA-src/include/mgba/core/core.h"
grep -nE 'videoBuffer|setVideoBuffer|VIDEO_BUFFER|color_t' "$H" | head -20
echo "--- coordinates / dimensions"
grep -rnE 'videoWidth|videoHeight|screenWidth|screenHeight' "$H" | head -10
echo "--- color_t"
grep -rn 'typedef.*color_t' "$HOME/mgba/mGBA-src/include/mgba/"*.h "$HOME/mgba/mGBA-src/include/mgba/core/"*.h 2>/dev/null | head -5
