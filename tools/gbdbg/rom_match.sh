#!/bin/bash
# rom_match.sh: load a savestate against both builds and see which one actually accepts it.
#
# A savestate carries the ROM CRC it was made with. Loading it into a different build either warns or silently produces a
# nonsense game state - which would look exactly like "the player will not move". The user plays work/topnd_en_final.gbc,
# while build/topnd_en.gbc was rebuilt after the text fixes.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
S="${1:-$REPO/build/topnd_en.ss1}"
cd "$MGBA"
python3 "$REPO/tools/gbdbg/extract_state.py" "$S" /tmp/state.bin >/dev/null

for rom in "$REPO/build/topnd_en.gbc" "/path/to/workspace/work/topnd_en_final.gbc"; do
  echo "=== $(basename "$(dirname "$rom")")/$(basename "$rom")"
  LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$rom" /tmp/state.bin 121 /tmp/rm "0:121:0x20" 2>&1 \
    | grep -E 'Savestate|scx=' | awk 'NR<=2 || NR%40==0'
done
