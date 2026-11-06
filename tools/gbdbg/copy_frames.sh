#!/bin/bash
# copy_frames.sh: copy rendered frames into the workspace so they can be inspected.
#   copy_frames.sh SRCDIR PREFIX
set -e
SRC="${1:-/tmp/trystates}"
PREFIX="${2:-t}"
DEST=/path/to/repo/work/movie
mkdir -p "$DEST"
for f in "$SRC"/*.png; do
  base=$(basename "$f" .png)
  case "$base" in
    *_0000) cp "$f" "$DEST/${PREFIX}_${base%_0000}_start.png" ;;
    *) cp "$f" "$DEST/${PREFIX}_${base}.png" ;;
  esac
done
ls "$DEST/${PREFIX}"_*_start.png 2>/dev/null | wc -l
