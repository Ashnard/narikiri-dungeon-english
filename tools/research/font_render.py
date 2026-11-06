"""font_render.py: render the ROM font sheet that the frame glyphs matched.

Glyphs are packed 16 bytes each starting at 0xA9D0B (every frame-cut glyph landed on a 16-byte grid from there).
Rendering the region in sheet order shows the whole Japanese font, which turns "which byte is か" into a lookup
once the code -> sheet-index table is known.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import nd

OUT = nd.ROOT / "work" / "fonthunt"
OUT.mkdir(parents=True, exist_ok=True)
SHEET = 0xA9D0B


def render(data, start, ntiles, cols=16, scale=3, label=True):
    rows = (ntiles + cols - 1) // cols
    pad = 12 if label else 0
    img = np.full((rows * (9 * scale + pad), cols * 9 * scale, 3), 25, dtype=np.uint8)
    for t in range(ntiles):
        off = start + t * 16
        if off + 16 > len(data):
            break
        cxo = (t % cols) * 9 * scale
        cyo = (t // cols) * (9 * scale + pad) + pad
        for y in range(8):
            l, h = data[off + y * 2], data[off + y * 2 + 1]
            for x in range(8):
                v = ((l >> (7 - x)) & 1) | (((h >> (7 - x)) & 1) << 1)
                col = [(25, 25, 30), (200, 200, 210), (255, 200, 120), (255, 255, 255)][v]
                img[cyo + y * scale:cyo + (y + 1) * scale, cxo + x * scale:cxo + (x + 1) * scale] = col
    im = Image.fromarray(img)
    if label:
        d = ImageDraw.Draw(im)
        for t in range(ntiles):
            cxo = (t % cols) * 9 * scale
            cyo = (t // cols) * (9 * scale + pad)
            d.text((cxo + 1, cyo + 1), f"{t:X}", fill=(120, 220, 120))
    return im


def main():
    data = nd.ROM.read_bytes()
    # The region around the sheet, in sheet order
    for name, start, n in (
        ("sheet_0", SHEET, 256),
        ("sheet_1", SHEET + 256 * 16, 256),
        ("sheet_2", SHEET + 512 * 16, 256),
        ("region_before", 0xA9000, 128),
    ):
        im = render(data, start, n)
        im.save(OUT / f"{name}.png")
        print(f"{name}: {start:#07X}..{start + n * 16:#07X} -> {OUT / (name + '.png')}  ({im.size[0]}x{im.size[1]})")

    # Which sheet index does each verified glyph sit at?
    hits = {0xA9D0B: "供", 0xAA34B: "、", 0xAA35B: "・", 0xAA45B: "お", 0xAA47B: "き",
            0xAA55B: "な", 0xAA56B: "に", 0xAA5AB: "は", 0xAA73B: "子"}
    print("\nsheet index from", hex(SHEET))
    for addr, ch in sorted(hits.items(), key=lambda kv: kv[0]):
        print(f"  {ch} idx {(addr - SHEET) // 16:4d} ({addr:#07X})")


if __name__ == "__main__":
    main()
