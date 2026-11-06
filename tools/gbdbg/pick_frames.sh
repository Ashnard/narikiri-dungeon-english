#!/bin/bash
# pick_frames.sh: copy specific rendered frames into the workspace for inspection.
#   pick_frames.sh SRC_FILE DEST_NAME [SRC_FILE DEST_NAME ...]
set -e
DEST=/path/to/repo/work/movie
mkdir -p "$DEST"
while [ $# -ge 2 ]; do
  cp "$1" "$DEST/$2.png"
  echo "$2 <- $1"
  shift 2
done
