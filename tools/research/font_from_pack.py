"""font_from_pack.py: convert condensed-font-pack's glyph sheet into GB 2bpp tiles and diff it against the ROM font.

The pack is a GB Studio font: a 128x112 PNG of 16x14 monochrome cells, one cell per code starting at 0x20. That is the
same 8x8 tile shape the game uses, so "adapting to the GBC tile format" is just unpacking each cell into the 2bpp planar
form (two bytes per row: low bitplane, then high bitplane).

This prints the chosen glyphs as ASCII art next to the ROM's current glyph so the layout assumption can be checked
before anything is written.

    python -X utf8 tools/research/font_from_pack.py --show A M
"""
import argparse
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT.parent / "condensed-font-pack" / "condensed.png"
SHEET_COLS = 16
SHEET_ROWS = 14
FIRST_CODE = 0x20          # GB Studio font sheets start at the space
ROM_FONT = 0xA990B


def cell_pixels(img, code):
    """8x8 list of 0..3 colour indices for `code`."""
    idx = code - FIRST_CODE
    col, row = idx % SHEET_COLS, idx // SHEET_COLS
    px = img.load()
    out = []
    for y in range(8):
        line = []
        for x in range(8):
            line.append(px[col * 8 + x, row * 8 + y] & 0x03)
        out.append(line)
    return out


def to_2bpp(pixels):
    """GB tile: for each row, low bitplane byte then high bitplane byte."""
    out = bytearray()
    for row in pixels:
        lo = hi = 0
        for x, value in enumerate(row):
            if value & 1:
                lo |= 0x80 >> x
            if value & 2:
                hi |= 0x80 >> x
        out += bytes([lo, hi])
    return bytes(out)


def art(pixels):
    return "\n".join("".join(" .#@"[v] for v in row) for row in pixels)


def rom_art(data, code):
    tile = data[ROM_FONT + code * 16:ROM_FONT + code * 16 + 16]
    rows = []
    for y in range(8):
        lo, hi = tile[y * 2], tile[y * 2 + 1]
        rows.append([((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1) for x in range(8)])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", nargs="*", default=["A", "M", "5"])
    ap.add_argument("--image", default=str(PACK))
    args = ap.parse_args()

    img = Image.open(args.image).convert("P")
    rom = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    for ch in args.show:
        code = ord(ch)
        pack = cell_pixels(img, code)
        print(f"=== {ch!r} (code {code:#04x}) from the pack")
        print(art(pack))
        print(f"--- the same code in the current ROM font")
        print(art(rom_art(rom, code)))
        print()


if __name__ == "__main__":
    main()
