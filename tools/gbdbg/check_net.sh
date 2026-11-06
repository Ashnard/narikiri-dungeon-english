#!/bin/bash
# check_net.sh: is git and network usable in WSL right now?
set +e
echo "git: $(command -v git || echo MISSING)"
echo "curl: $(command -v curl || echo MISSING)"
echo "binjgb clone present: $(test -d "$HOME/binjgb" && echo yes || echo no)"
echo "--- try clone"
rm -rf "$HOME/mgba/mGBA-src"
timeout 60 git clone --depth 1 --branch 0.10.5 https://github.com/mgba-emu/mgba.git "$HOME/mgba/mGBA-src"
echo "clone exit: $?"
ls "$HOME/mgba/mGBA-src/include/mgba/core/" 2>/dev/null | head -5
