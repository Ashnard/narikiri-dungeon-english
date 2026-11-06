#!/bin/bash
# verify_inject.sh: prove the font injection did not break text rendering.
# Runs the same self-driving glyph watch against the injected ROM. If it still reports a glyph write at the known
# instruction, the text pipeline is intact.
set -e
GBDBG="${GBDBG:-$HOME/gbdbg}"
REPO="/path/to/repo"
ROM="$REPO/work/font4/topnd_font4.gbc"

{
  echo "frames 600"
  echo "watchm 99C2 600 auto e0"
  echo "quit"
} | "$GBDBG" "$ROM"
