#!/bin/bash
# title_input.sh: seed the title screen, then press A and compare against a no-input run at the same frame.
#
# Earlier tests pressed A from frame 0, while the boot logo ignores input, so they proved nothing. Here the game is run
# for 700 frames first (past the logo), then A is pressed and the frames are compared.
set -e
MGBA="$HOME/mgba"
REPO="/path/to/repo"
ROM="$REPO/build/topnd_en.gbc"
cd "$MGBA"

echo "--- no input, 900 frames"
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$ROM" - 900 /tmp/t_none >/dev/null 2>&1 || true
echo "--- A from frame 700 to 900"
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$ROM" - 900 /tmp/t_a "700:900:0x01" >/dev/null 2>&1 || true
echo "--- START from frame 700 to 900"
LD_LIBRARY_PATH="$MGBA/build" ./mgbarun "$ROM" - 900 /tmp/t_start "700:900:0x08" >/dev/null 2>&1 || true

for f in 700 750 800 850 899; do
  a=$(md5sum /tmp/t_none_0${f}.png 2>/dev/null | cut -d' ' -f1)
  b=$(md5sum /tmp/t_a_0${f}.png 2>/dev/null | cut -d' ' -f1)
  c=$(md5sum /tmp/t_start_0${f}.png 2>/dev/null | cut -d' ' -f1)
  echo "frame $f  none=$a  A=$b  START=$c"
done
