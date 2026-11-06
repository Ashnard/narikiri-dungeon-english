"""glyph_map.py: cut every text-box glyph straight from the rendered frame and print it as ASCII art.

This is the ground truth the code table must match: what the player sees, cell by cell. Text box geometry is
verified in docs/re/font.md (rows 13-17 of the BG window, glyphs start at column 2, 8x8 cells).
"""
from pathlib import Path

import numpy as np
from PIL import Image

import nd

OUT = nd.ROOT / "work" / "glyphmap"
OUT.mkdir(parents=True, exist_ok=True)


def cell_art(arr, row, col):
    cell = arr[row * 8:(row + 1) * 8, col * 8:(col + 1) * 8, :3].mean(axis=2)
    return ["".join("#" if p < 128 else "." for p in line) for line in cell]


def line_art(arr, row, cols=range(2, 14)):
    arts = [cell_art(arr, row, c) for c in cols]
    out = []
    for y in range(8):
        out.append("  ".join(a[y] for a in arts).rstrip())
    return "\n".join(out)


def main():
    pb = nd.new_emulator()
    nd.open_prologue(pb)
    for page in (1, 2):
        nd.prologue_page(pb, page)
        img = pb.screen.image
        img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(OUT / f"page{page}.png")
        arr = np.asarray(pb.screen.ndarray)
        print(f"===== page {page} line 1 (row 14)")
        print(line_art(arr, 14))
        print(f"----- page {page} line 2 (row 16)")
        print(line_art(arr, 16))
        print()
    pb.stop(save=False)


if __name__ == "__main__":
    main()
