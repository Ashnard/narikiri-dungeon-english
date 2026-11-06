"""font_hunt.py: find the glyph bitmaps in ROM, starting from bitmaps cut out of the frame.

The frame gives exact 8x8 glyphs (docs/re/font.md). A GB tile is 16 bytes: 8 rows of (lo, hi). A drawn glyph's
pixels map back to 2-bit values, and the ROM copy may store the shape in the lo plane only, the hi plane only, or
both. For each visible glyph this searches all three encodings and reports where in the ROM it was found - which
locates the font sheet, and the sheet order is what the code table indexes.

    python -X utf8 font_hunt.py
"""
from pathlib import Path

import numpy as np

import nd

OUT = nd.ROOT / "work" / "fonthunt"
OUT.mkdir(parents=True, exist_ok=True)
ROM = nd.ROM


def cell_bits(arr, row, col):
    """8x8 grid of 0..3 from the frame (white bg = 0, dark text = 3)."""
    cell = arr[row * 8:(row + 1) * 8, col * 8:(col + 1) * 8, :3].mean(axis=2)
    bits = np.zeros((8, 8), dtype=np.uint8)
    bits[cell < 128] = 3
    return bits


def encodings(bits):
    """The three plausible 16-byte GB tile encodings of a 2bpp glyph."""
    lo = np.zeros((8, 8), dtype=np.uint8)
    hi = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        for x in range(8):
            v = int(bits[y][x])
            lo[y][x] = v & 1
            hi[y][x] = (v >> 1) & 1

    def pack(plane):
        out = bytearray()
        for y in range(8):
            byte = 0
            for x in range(8):
                byte = (byte << 1) | int(plane[y][x])
            out.append(byte)
        return bytes(out)

    both = bytearray()
    for i in range(8):
        both += bytes([pack(lo)[i], pack(hi)[i]])
    lo_only = bytearray()
    for i in range(8):
        lo_only += bytes([pack(lo)[i], 0])
    hi_only = bytearray()
    for i in range(8):
        hi_only += bytes([0, pack(hi)[i]])
    return {"both": bytes(both), "lo_only": bytes(lo_only), "hi_only": bytes(hi_only)}


def find_all(data, needle, limit=8):
    hits, s = [], 0
    while len(hits) < limit:
        o = data.find(needle, s)
        if o < 0:
            break
        hits.append(o)
        s = o + 1
    return hits


def main():
    data = ROM.read_bytes()
    pb = nd.new_emulator()
    nd.open_prologue(pb)
    nd.prologue_page(pb, 1)
    arr = np.asarray(pb.screen.ndarray)[:, :, :3].mean(axis=2)
    arr3 = np.repeat(arr[:, :, None], 3, axis=2)
    pb.stop(save=False)

    # page 1 line 1 cells 0..11 = ・・・子供には、おおきな
    glyphs = "\u30fb\u30fb\u30fb\u5b50\u4f9b\u306b\u306f\u3001\u304a\u304a\u304d\u306a"
    lines = []
    for i, ch in enumerate(glyphs):
        bits = cell_bits(arr3, 14, 2 + i)
        lines.append(f"--- cell {i:2d} = {ch}")
        for y in range(8):
            lines.append("    " + "".join("#" if bits[y][x] else "." for x in range(8)))
        for name, pat in encodings(bits).items():
            hits = find_all(data, pat)
            lines.append(f"    {name:8s} {pat.hex()}  hits: {[hex(h) for h in hits]}")
        lines.append("")
    text = "\n".join(lines)
    (OUT / "hits.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
