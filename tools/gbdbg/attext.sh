#!/bin/bash
# atttext.sh: drive to the dialogue, save a state there, and dump the tiles the text row references.
# Once the state is saved, later experiments can `load` it instead of replaying 8000 frames of input.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
STATE="$REPO/work/shots/text.state"

{
  echo "frames 600"
  for _ in $(seq 1 200); do
    echo "press a"
    echo "frames 20"
    echo "press start"
    echo "frames 20"
  done
  echo "save $STATE"
  echo "regs"
  echo "tilemap 9800"
  echo "tiledata E0 16"
  echo "quit"
} | "$GBDBG" "$ROM"
