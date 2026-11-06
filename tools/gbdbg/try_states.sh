#!/bin/bash
# try_states.sh: run each savestate with a direction held and report whether the screen changes at all.
#
#   try_states.sh BUTTON FRAMES [start-frame]
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
BUTTON="${1:-LEFT}"
FRAMES="${2:-90}"
OUT=/tmp/trystates
mkdir -p "$OUT"

for n in 1 2 3 4; do
  ss="$REPO/build/topnd_en.ss$n"
  [ -f "$ss" ] || continue
  python3 "$REPO/tools/gbdbg/extract_state.py" "$ss" /tmp/state.bin >/dev/null
  LD_LIBRARY_PATH="$MGBA/build" "$MGBA/mgbarun" "$REPO/build/topnd_en.gbc" /tmp/state.bin \
      "$FRAMES" "$OUT/ss$n" "0:$FRAMES:$BUTTON" 2>/dev/null | tail -1 >/dev/null
  first="$OUT/ss${n}_0000.png"
  last=$(ls "$OUT/ss${n}_"*.png | tail -1)
  h1=$(md5sum "$first" | cut -d' ' -f1)
  h2=$(md5sum "$last" | cut -d' ' -f1)
  if [ "$h1" = "$h2" ]; then
    echo "ss$n: NO CHANGE  ($h1)"
  else
    echo "ss$n: changed    $h1 -> $h2   ($(basename "$last"))"
  fi
done
echo "frames in $OUT"
