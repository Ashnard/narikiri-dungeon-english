"""show_tiles.py: render a labelled grid of ROM font tiles, so glyphs can be identified by eye.

Two sheets were found by matching frame-cut glyph bitmaps against the ROM (docs/re/text.md):
  * main sheet at 0xA9D0B, indexed by `code - 0x40`   (codes 0x40..0xFF)
  * dakuten sheet at 0xA990B, indexed by `code`       (codes 0x00..0x3F)

    python -X utf8 show_tiles.py --codes E7-FF          # main sheet, codes E7..FF
    python -X utf8 show_tiles.py --codes 03-06          # low sheet
    python -X utf8 show_tiles.py --index A7-BF          # main sheet by raw index
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import nd

MAIN = 0xA9D0B
LOW = 0xA990B
OUT = nd.ROOT / "work" / "fontshow"
PAL = [(15, 15, 20), (190, 190, 200), (255, 200, 120), (255, 255, 255)]


def parse_range(text):
    lo, _, hi = text.partition("-")
    return int(lo, 16), int(hi, 16)


def render(data, items, scale=9, cols=8):
    """items: list of (label, opcodes offset)."""
    rows = (len(items) + cols - 1) // cols
    pad = 20
    img = np.full((rows * (9 * scale + pad), cols * 10 * scale, 3), 15, dtype=np.uint8)
    for t, (label, _idx, base) in enumerate(items):
        off = base + _idx * 16
        cxo = (t % cols) * 10 * scale
        cyo = (t // cols) * (9 * scale + pad) + pad
        if off + 16 > len(data):
            continue
        for y in range(8):
            lo, hi = data[off + y * 2], data[off + y * 2 + 1]
            for x in range(8):
                v = ((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1)
                img[cyo + y * scale:cyo + (y + 1) * scale, cxo + x * scale:cxo + (x + 1) * scale] = PAL[v]
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for t, (label, _idx, _base) in enumerate(items):
        cxo = (t % cols) * 10 * scale
        cyo = (t // cols) * (9 * scale + pad)
        d.text((cxo + 2, cyo + 4), label, fill=(120, 240, 120))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--codes", help="hex range of CODES, e.g. E7-FF")
    ap.add_argument("--index", help="hex range of sheet INDICES, e.g. A7-BF")
    ap.add_argument("--low", action="store_true", help="use the dakuten sheet (indexed by code)")
    ap.add_argument("--tag", default="tiles")
    args = ap.parse_args()

    data = nd.ROM.read_bytes()
    OUT.mkdir(parents=True, exist_ok=True)

    if args.codes:
        lo, hi = parse_range(args.codes)
        if args.low:
            items = [(f"{c:02X}", c, LOW) for c in range(lo, hi + 1)]
        else:
            items = [(f"{c:02X}", c - 0x40, MAIN) for c in range(lo, hi + 1)]
    elif args.index:
        lo, hi = parse_range(args.index)
        items = [(f"{i:02X}", i, MAIN) for i in range(lo, hi + 1)]
    else:
        raise SystemExit("give --codes or --index")

    im = render(data, items)
    p = OUT / f"{args.tag}.png"
    im.save(p)
    print(f"wrote {p}  ({len(items)} tiles, {im.size[0]}x{im.size[1]})")


if __name__ == "__main__":
    main()
