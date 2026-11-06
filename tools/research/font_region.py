"""font_region.py: inspect the ROM region where the drawn glyphs were found.

Each glyph from the frame matched exactly one 16-byte pattern, all ending in 0xB mod 16 and clustered around
0xAA300-0xAA800 (bank 42). Dump the raw bytes there and render the region as tiles to see whether it is a font
sheet, a table of records, or something else.
"""
from pathlib import Path

import numpy as np
from PIL import Image

import nd

OUT = nd.ROOT / "work" / "fonthunt"
OUT.mkdir(parents=True, exist_ok=True)

HITS = {0xAA34B: "、", 0xAA35B: "・", 0xAA45B: "お", 0xAA47B: "き", 0xAA55B: "な",
        0xAA56B: "に", 0xAA5AB: "は", 0xAA73B: "子", 0xA9D0B: "供"}


def main():
    data = nd.ROM.read_bytes()

    print("=== raw bytes around the clusters")
    for base in (0xAA340, 0xAA450, 0xAA730, 0xA9D00):
        print(f"-- {base:#07X}")
        for off in range(base, base + 0x60, 16):
            chunk = data[off:off + 16]
            asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
            print(f"  {off:07X}: {' '.join(f'{c:02X}' for c in chunk)}  {asc}")

    print("\n=== hit offsets")
    for addr, ch in sorted(HITS.items()):
        print(f"  {ch} {addr:#07X}: mod16={addr % 16:#x}  -0xA9000={addr - 0xA9000:#x}  -0xA9D00={addr - 0xA9D00:#x}")

    lo, hi = 0xA9000, 0xAB000
    scale, cols = 2, 16
    ntiles = (hi - lo) // 16
    rows = (ntiles + cols - 1) // cols
    img = np.full((rows * 9 * scale, cols * 9 * scale, 3), 30, dtype=np.uint8)
    for t in range(ntiles):
        off = lo + t * 16
        cxo, cyo = (t % cols) * 9 * scale, (t // cols) * 9 * scale
        for y in range(8):
            l, h = data[off + y * 2], data[off + y * 2 + 1]
            for x in range(8):
                v = ((l >> (7 - x)) & 1) | (((h >> (7 - x)) & 1) << 1)
                col = [(30, 30, 40), (200, 200, 210), (255, 200, 120), (255, 255, 255)][v]
                img[cyo + y * scale:cyo + (y + 1) * scale, cxo + x * scale:cxo + (x + 1) * scale] = col
    Image.fromarray(img).save(OUT / "region_A9000.png")
    print(f"\nrendered {ntiles} tiles from {lo:#X} -> {OUT / 'region_A9000.png'}")


if __name__ == "__main__":
    main()
