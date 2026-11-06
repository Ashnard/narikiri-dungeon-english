"""resolve_last.py: identify the final 9 unmapped codes from context.

Remaining: 0x03 0x04 0x05 0x06 (low sheet) and 0xA7-0xAB (main sheet). 0x04 appears as the first character of both
twins' names ("<04>る と <04>れ") in the intro, so it matters.

Approach without guessing: render the tiles very large, and print each code's most common decoded contexts so a
candidate can be checked against Japanese that has to make sense.
"""
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import nd
import charmap_solved as cs

OUT = nd.ROOT / "work" / "fontshow"
OUT.mkdir(parents=True, exist_ok=True)
MAIN = 0xA9D0B
LOW = 0xA990B
PAL = [(15, 15, 20), (190, 190, 200), (255, 200, 120), (255, 255, 255)]
CODES = [0x03, 0x04, 0x05, 0x06, 0xA7, 0xA8, 0xA9, 0xAA, 0xAB]
TEXT_BANKS = [0, 3, 4, 5, 9, 11, 29, 30, 33, 35, 36, 38, 39, 40, 42, 70, 79]


def render(data, path, scale=12, cols=5):
    rows = (len(CODES) + cols - 1) // cols
    pad = 22
    img = np.full((rows * (9 * scale + pad), cols * 10 * scale, 3), 15, dtype=np.uint8)
    for t, c in enumerate(CODES):
        base, idx = (LOW, c) if c < 0x40 else (MAIN, c - 0x40)
        off = base + idx * 16
        cxo = (t % cols) * 10 * scale
        cyo = (t // cols) * (9 * scale + pad) + pad
        for y in range(8):
            lo, hi = data[off + y * 2], data[off + y * 2 + 1]
            for x in range(8):
                v = ((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1)
                img[cyo + y * scale:cyo + (y + 1) * scale, cxo + x * scale:cxo + (x + 1) * scale] = PAL[v]
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for t, c in enumerate(CODES):
        cxo = (t % cols) * 10 * scale
        cyo = (t // cols) * (9 * scale + pad)
        d.text((cxo + 3, cyo + 5), f"{c:02X}", fill=(120, 240, 120))
    im.save(path)
    print("wrote", path)


def contexts(data):
    ctx = defaultdict(Counter)
    for bank in TEXT_BANKS:
        lo = bank * 0x4000
        hi = min(lo + 0x4000, len(data))
        for i in range(lo, hi):
            b = data[i]
            if b not in CODES:
                continue
            s = ""
            for k in range(-3, 4):
                j = i + k
                if not (0 <= j < len(data)):
                    continue
                bb = data[j]
                if bb in CODES:
                    s += "[" + f"{bb:02X}" + "]"
                elif bb in cs.CMAP:
                    s += cs.CMAP[bb]
                else:
                    s += f"<{bb:02X}>"
            ctx[b][s] += 1
    for c in CODES:
        print(f"\n== {c:02X}: {sum(ctx[c].values())} occurrences")
        for text, n in ctx[c].most_common(8):
            print(f"   {n:4d}  {text}")


def main():
    data = nd.ROM.read_bytes()
    render(data, OUT / "last9.png")
    contexts(data)


if __name__ == "__main__":
    main()
