"""font_find_ascii.py: locate the ASCII font sheet by matching glyphs from a screenshot against ROM tiles.

Reuses font_hunt.py's encodings (a drawn glyph may live in the lo plane, the hi plane, or both) but takes its glyphs
from any screenshot, at an address the caller names. VRAM cannot be read in this PyBoy build, so the frame is the only
source of glyph shapes.

    python -X utf8 tools/research/font_find_ascii.py work/dismiss/en_33.png "LOTS TO READ IN THIS HOUSE" 0
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import nd
from font_hunt import encodings, find_all

ROM = nd.ROOT / "build" / "topnd_en.gbc"


def shape_from_png(path, cell_index, x0=16, y0=112):
    img = np.asarray(Image.open(path).convert("L"))
    col = cell_index
    cell = img[y0:y0 + 8, x0 + col * 8:x0 + col * 8 + 8]
    bits = np.zeros((8, 8), dtype=np.uint8)
    bits[cell < 128] = 3
    return bits


def main():
    path = Path(sys.argv[1])
    text = sys.argv[2]
    start = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    data = ROM.read_bytes()

    for i, ch in enumerate(text):
        if ch == " ":
            continue
        bits = shape_from_png(path, start + i)
        print(f"--- cell {start + i:2d} = {ch!r}")
        for line in bits:
            print("    " + "".join("#" if v else "." for v in line))
        for name, pat in encodings(bits).items():
            hits = find_all(data, pat)
            if hits:
                print(f"    {name:8s} hits: {[hex(h) for h in hits]}")


if __name__ == "__main__":
    main()
