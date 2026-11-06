"""sheet_slices.py: render the ROM font sheet in slices with exact indices, to read the block layout.

The kana arithmetic already fits (お 117, き 119, な 133, に 134, は 138 all agree with あ at 113 and no small
kana). This renders indices 0x00-0xFF in labelled slices so each block boundary can be read off directly - in
particular where the Latin block starts, which is what ties codes to sheet indices.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import nd

OUT = nd.ROOT / "work" / "fonthunt"
OUT.mkdir(parents=True, exist_ok=True)
SHEET = 0xA9D0B


def slice_png(data, first, count, scale=6, cols=16):
    rows = (count + cols - 1) // cols
    pad = 16
    w = cols * 9 * scale
    h = rows * (9 * scale + pad)
    img = np.full((h, w, 3), 20, dtype=np.uint8)
    for t in range(count):
        idx = first + t
        off = SHEET + idx * 16
        if off + 16 > len(data):
            break
        cxo = (t % cols) * 9 * scale
        cyo = (t // cols) * (9 * scale + pad) + pad
        for y in range(8):
            l, hb = data[off + y * 2], data[off + y * 2 + 1]
            for x in range(8):
                v = ((l >> (7 - x)) & 1) | (((hb >> (7 - x)) & 1) << 1)
                col = [(20, 20, 26), (190, 190, 200), (255, 200, 120), (255, 255, 255)][v]
                img[cyo + y * scale:cyo + (y + 1) * scale, cxo + x * scale:cxo + (x + 1) * scale] = col
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for t in range(count):
        idx = first + t
        cxo = (t % cols) * 9 * scale
        cyo = (t // cols) * (9 * scale + pad)
        d.text((cxo + 2, cyo + 3), f"{idx:02X}", fill=(110, 230, 110))
    return im


def main():
    data = nd.ROM.read_bytes()
    for first in (0x00, 0x40, 0x80, 0xC0):
        im = slice_png(data, first, 0x40)
        p = OUT / f"slice_{first:02X}.png"
        im.save(p)
        print(f"indices {first:02X}..{first + 0x40:02X} -> {p}  ({im.size[0]}x{im.size[1]})")


if __name__ == "__main__":
    main()
