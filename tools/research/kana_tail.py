"""kana_tail.py: read the sheet indices around わ/を/ん exactly, and check the を/ん codes.

Decoding menu strings gives "ませを" where Japanese requires "ません", while the hiragana run あ=B1.. is otherwise
verified. So one of the last kana codes is mis-assigned. Render indices 0x98-0xA8 at high zoom and print the raw
bytes of a few "ません" candidates to settle it.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import nd

OUT = nd.ROOT / "work" / "fonthunt"
SHEET = 0xA9D0B


def render(data, first, count, scale=10, cols=8):
    rows = (count + cols - 1) // cols
    pad = 20
    img = np.full((rows * (9 * scale + pad), cols * 10 * scale, 3), 15, dtype=np.uint8)
    for t in range(count):
        idx = first + t
        off = SHEET + idx * 16
        cxo = (t % cols) * 10 * scale
        cyo = (t // cols) * (9 * scale + pad) + pad
        for y in range(8):
            l, hb = data[off + y * 2], data[off + y * 2 + 1]
            for x in range(8):
                v = ((l >> (7 - x)) & 1) | (((hb >> (7 - x)) & 1) << 1)
                col = [(15, 15, 20), (190, 190, 200), (255, 200, 120), (255, 255, 255)][v]
                img[cyo + y * scale:cyo + (y + 1) * scale, cxo + x * scale:cxo + (x + 1) * scale] = col
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for t in range(count):
        idx = first + t
        cxo = (t % cols) * 10 * scale
        cyo = (t // cols) * (9 * scale + pad)
        d.text((cxo + 2, cyo + 4), f"{idx:02X}/c{idx + 0x40:02X}", fill=(120, 240, 120))
    return im


def main():
    data = nd.ROM.read_bytes()
    im = render(data, 0x98, 0x10)
    im.save(OUT / "kana_tail.png")
    print("wrote", OUT / "kana_tail.png")

    print("\nraw bytes of menu strings containing ませ (CF BE):")
    pat = bytes([0xCF, 0xBE])
    s = 0
    n = 0
    while n < 8:
        o = data.find(pat, s)
        if o < 0:
            break
        run = data[o:o + 6]
        print(f"  {o:#07X}: {run.hex()}  bytes after ませ: {run[2:4].hex()}")
        s = o + 1
        n += 1


if __name__ == "__main__":
    main()
