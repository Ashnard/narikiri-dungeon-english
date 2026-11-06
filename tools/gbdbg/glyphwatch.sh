#!/bin/bash
# glyphwatch.sh: reach the prologue with the input sequence that is known to work, then catch a GLYPH write.
# The recipe (frames 600, then alternating A/START with 20 frames between, 200 times) comes from deep.sh, which is the
# only sequence so far that actually reaches the dialogue in this harness.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"

{
  echo "frames 600"
  for _ in $(seq 1 200); do
    echo "press a"
    echo "frames 20"
    echo "press start"
    echo "frames 20"
  done
  echo "tilemap 9800"
  echo "regs"
  # minval 0xE0: only a glyph tile counts, the box fill comes first and is not what we are hunting
  echo "watchm 99C2 4000 a e0"
  echo "quit"
} | "$GBDBG" "$ROM"
