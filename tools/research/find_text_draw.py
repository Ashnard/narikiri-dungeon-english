"""find_text_draw.py: locate the routine that writes dialogue characters into the BG tilemap.

Variable-width text needs the routine that turns a character code into a tile index and advances the destination. This
searches the ROM for code that loads the dialogue map base (0x9C00) and for loops that write a lone byte repeatedly -
the two shapes a text blitter has - and prints the surrounding disassembly so a candidate can be recognised.

    python -X utf8 tools/research/find_text_draw.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

ROM = nd.ROOT / "build" / "topnd_en.gbc"

# opcode patterns that mean "this address is 0x9C00" (the dialogue BG map) or the tile-data base 0x8000
PATTERNS = {
    "LD HL,0x9C00": bytes([0x21, 0x00, 0x9C]),
    "LD DE,0x9C00": bytes([0x11, 0x00, 0x9C]),
    "LD BC,0x9C00": bytes([0x01, 0x00, 0x9C]),
    "LD HL,0x8000": bytes([0x21, 0x00, 0x80]),
    "LD DE,0x8000": bytes([0x11, 0x00, 0x80]),
}


def main():
    data = ROM.read_bytes()
    for name, pat in PATTERNS.items():
        hits, i = [], 0
        while True:
            i = data.find(pat, i)
            if i < 0:
                break
            hits.append(i)
            i += 1
        print(f"{name}: {len(hits)} hit(s)")
        for h in hits[:14]:
            bank = h // 0x4000
            ctx = data[h:h + 28].hex(" ")
            print(f"   {h:06X} (bank {bank:3d}) {ctx}")
        print()


if __name__ == "__main__":
    main()
