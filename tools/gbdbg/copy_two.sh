#!/bin/bash
# copy_two.sh: copy two rendered frames into the workspace for inspection.
#   copy_two.sh SRC_A NAME_A SRC_B NAME_B
set -e
DEST=/path/to/repo/work/mgba_test
mkdir -p "$DEST"
cp "$1" "$DEST/$2.png"
cp "$3" "$DEST/$4.png"
echo "copied $2 and $4"
