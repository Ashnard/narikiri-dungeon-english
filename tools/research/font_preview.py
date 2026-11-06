"""font_preview.py: render the same text line three ways so the font decision is made on pixels, not description.

  A) the font already in the ROM (glyphs ~5-6 px inside an 8 px cell, advance 8)
  B) the condensed pack at advance 8 (its glyphs are only 3-4 px wide, so this is what a straight swap would look
     like - tiny letters with big gaps)
  C) the condensed pack at advance 4 (two glyphs share a tile) - the variable-width target

Scaled 4x, because at 160x144 the difference is hard to judge.

    python -X utf8 tools/research/font_preview.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

import nd

ROOT = nd.ROOT
ROM = ROOT / "build" / "topnd_en.gbc"
PACK = ROOT.parent / "condensed-font-pack" / "condensed.png"
OUT = ROOT / "work" / "font"
FONT_BASE = 0xA990B          # 16 bytes per code, indexed by byte value (verified)
TEXT = "SAVE WHAT YOU WANT KEPT"


def rom_glyph(data, code):
    off = FONT_BASE + code * 16
    out = np.zeros((8, 8), dtype=bool)
    for y in range(8):
        lo, hi = data[off + y * 2], data[off + y * 2 + 1]
        for x in range(8):
            out[y, x] = bool((lo >> (7 - x)) & 1) or bool((hi >> (7 - x)) & 1)
    return out


def pack_glyph(sheet, code):
    idx = code - 32
    if idx < 0 or idx >= 16 * 14:
        return np.zeros((8, 8), dtype=bool)
    c, r = idx % 16, idx // 16
    cell = sheet[r * 8:(r + 1) * 8, c * 8:(c + 1) * 8]
    return np.isin(cell, (2, 4))


def compose(glyphs, advance, scale=4, height=16):
    """Lay glyphs out at `advance` pixels. A glyph is clipped to its own slot, so nothing bleeds into the next cell."""
    width = max(1, advance * len(glyphs)) + advance
    canvas = np.zeros((height, width), dtype=bool)
    x = 0
    for g in glyphs:
        w = min(g.shape[1], advance)
        canvas[4:12, x:x + w] |= g[:, :w]
        x += advance
    img = Image.fromarray((~canvas * 255).astype(np.uint8))
    return img.resize((width * scale, height * scale), Image.NEAREST)


def actual_size(glyphs, advance, height=16):
    """Same line at 1:1, inside a 160 px wide frame, which is the real screen width."""
    width = 160
    canvas = np.zeros((height, width), dtype=bool)
    x = 8
    for g in glyphs:
        w = min(g.shape[1], advance)
        if x + w > width:
            break
        canvas[4:12, x:x + w] |= g[:, :w]
        x += advance
    return Image.fromarray((~canvas * 255).astype(np.uint8))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = ROM.read_bytes()
    sheet = np.asarray(Image.open(PACK))

    a = compose([rom_glyph(data, ord(c)) for c in TEXT], 8)
    b = compose([pack_glyph(sheet, ord(c)) for c in TEXT], 8)
    c = compose([pack_glyph(sheet, ord(c)) for c in TEXT], 4)
    d = compose([pack_glyph(sheet, ord(c)) for c in TEXT], 5)

    rows = [("A: ROM font, advance 8 (16 chars/line)", a),
            ("B: pack font, advance 8 (sparse - a straight swap)", b),
            ("C: pack font, advance 4 (32 chars/line, letters touch)", c),
            ("D: pack font, advance 5 (28 chars/line, 1 px gap)", d)]
    width = max(r[1].width for r in rows) + 20
    height = sum(r[1].height + 22 for r in rows) + 10
    out = Image.new("L", (width, height), 255)
    y = 6
    for _, im in rows:
        out.paste(im, (10, y))
        y += im.height + 22
    out.save(OUT / "compare.png")
    print("wrote", OUT / "compare.png")

    # the two realistic candidates at actual game size
    strips = [actual_size([rom_glyph(data, ord(ch)) for ch in TEXT], 8),
              actual_size([pack_glyph(sheet, ord(ch)) for ch in TEXT], 4),
              actual_size([pack_glyph(sheet, ord(ch)) for ch in TEXT], 5)]
    tall = Image.new("L", (160, 16 * len(strips) + 8), 255)
    for i, s in enumerate(strips):
        tall.paste(s, (0, i * 16 + 4))
    tall.resize((160 * 3, (16 * len(strips) + 8) * 3), Image.NEAREST).save(OUT / "compare_1x.png")
    print("wrote", OUT / "compare_1x.png", "- actual size, 3x upscaled for viewing")


if __name__ == "__main__":
    main()
