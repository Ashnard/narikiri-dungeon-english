#!/bin/bash
# vl_exports.sh: does the library expose video-log playback?
set -e
nm -D "$HOME/mgba/build/libmgba.so.0.10.5" | grep ' T ' | awk '{print $3}' | grep -i 'videolog' | sort | head -30
