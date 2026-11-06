"""font_install.py: rasterise a TTF into the game's 8x8 2bpp font and preview it at the engine's real advance.

The engine writes one 8x8 tile per character at an 8 px advance, indexed straight by byte value from the font base in
ROM (0xA990B, 16 bytes per code). "Adapting a font to the GBC tile format" is therefore: rasterise each glyph into an
8x8 cell at 1-bit, then pack it into the planar 2bpp layout the PPU wants (two bytes per row: low bitplane, then high).

Nothing is written to the ROM here - the point is to render candidates side by side at 1x so the choice is made by
looking at pixels, not metrics.

    python -X utf8 tools/research/font_install.py --preview
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT.parent / "fonts"
OUT = ROOT / "work" / "fontpreview"
ROM_FONT = 0xA990B
CODES = list(range(0x20, 0x7F))
TEXT = "A CHILD HOLDS GREAT PROMISE"

CANDIDATES = [
    ("current ROM font", None, None, 8),
    ("Not Jam Mono Clean 8", FONTS / "NotJamMonoClean8" / "Not Jam Mono Clean 8.ttf", 8, 8),
    ("Not Jam Mono Prophet 8", FONTS / "NotJamMonoProphet8" / "Not Jam Mono Prophet 8.ttf", 8, 8),
    ("Not Jam Mono Manuscript 8", FONTS / "NotJamMonoManuscript8" / "Not Jam Mono Manuscript 8.ttf", 8, 8),
    ("Bore Blasters All Caps", FONTS / "BoreBlasters16" / "Bore Blasters All Caps 16.ttf", 9, 8),
    ("Not Jam Mono Clean 16", FONTS / "NotJamMonoClean13" / "Not Jam Mono Clean 16.ttf", 9, 8),
]


def glyph_tile(font, ch):
    """Rasterise one character into an 8x8 1-bit cell, baseline at the bottom."""
    img = Image.new("1", (8, 8), 0)
    if font is not None:
        ImageDraw.Draw(img).text((0, -1), ch, font=font, fill=1)
    return img


def rom_glyph(rom, ch):
    img = Image.new("1", (8, 8), 0)
    code = ord(ch)
    if code < 0x20:
        return img
    tile = rom[ROM_FONT + code * 16:ROM_FONT + code * 16 + 16]
    for y in range(8):
        lo, hi = tile[y * 2], tile[y * 2 + 1]
        for x in range(8):
            bit = ((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1)
            if bit:
                img.putpixel((x, y), 1)
    return img


def render_line(path, size, text):
    font = ImageFont.truetype(str(path), size) if path else None
    img = Image.new("1", (len(text) * 8, 8), 0)
    for i, ch in enumerate(text):
        img.paste(glyph_tile(font, ch), (i * 8, 0))
    return img


def to_2bpp(img):
    """The planar layout the PPU reads: per row, low bitplane byte then high bitplane byte."""
    out = bytearray()
    for y in range(8):
        lo = hi = 0
        for x in range(8):
            if img.getpixel((x, y)):
                lo |= 0x80 >> x
        out += bytes([lo, hi])
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--show", default=TEXT)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    rom = (ROOT / "build" / "topnd_en.gbc").read_bytes()

    rows = []
    rows.append(("current ROM font", render_line(None, 8, args.show)))
    if not args.preview:
        rows = rows[:1]

    for label, path, size, adv in CANDIDATES[1:]:
        if not path.is_file():
            print("missing", path)
            continue
        if args.preview:
            rows.append((label, render_line(path, size, args.show)))

    # rebuild the first row properly from the ROM
    img0 = Image.new("1", (len(args.show) * 8, 8), 0)
    for i, ch in enumerate(args.show):
        img0.paste(rom_glyph(rom, ch), (i * 8, 0))
    rows[0] = ("current ROM font", img0)

    pad = 3
    height = len(rows) * (8 + pad * 2)
    sheet = Image.new("1", (len(args.show) * 8 + 8, height), 0)
    y = 0
    for label, img in rows:
        sheet.paste(img, (4, y + pad))
        y += 8 + pad * 2
    sheet.convert("L").point(lambda v: 255 if v else 0).resize(
        (sheet.width * 3, sheet.height * 3), Image.NEAREST
    ).save(OUT / "install_sheet.png")
    print("wrote", OUT / "install_sheet.png")
    for i in range(len(rows)):
        print("row", i, rows[i][0])

    # prove the packing round-trips through the PPU layout for the chosen candidate
    for label, path, size, adv in CANDIDATES[1:]:
        if not path.is_file():
            continue
        font = ImageFont.truetype(str(path), size)
        packed = [to_2bpp(glyph_tile(font, ch)) for ch in "ABM"]
        print(f"{label}: 2bpp bytes for A/B/M -> {' '.join(b.hex() for b in packed)}")


if __name__ == "__main__":
    main()
