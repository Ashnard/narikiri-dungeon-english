#!/bin/bash
# smoke.sh: check the rebuilt gbdbg harness boots the English build and answers commands.
set -e
B=/path/to/repo
cd "$HOME"
printf 'frames 60\nregs\nfbstat\ntilemap 14\nquit\n' | ./gbdbg "$B/build/topnd_en.gbc" 2>&1 | head -25
