#!/bin/bash
# drive_intro.sh: mash through the prologue in binjgb and report where the game ends up.
set -e
B=/path/to/repo
cd "$HOME"
printf 'drive 700\nregs\nfbstat\nshot /tmp/intro.ppm\nquit\n' | ./gbdbg "$B/build/topnd_en.gbc" 2>&1 | tail -6
