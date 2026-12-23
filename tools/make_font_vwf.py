"""make_font_vwf.py: the ROM font tables, plus the golden renderer that must match them.

The glyphs come from script/font_drawings.py: LIGHT for dialogue, BOLD for menus. The numbers of the menu font are the
game's own, read from the Japanese dump. Products, all for the dialogue font:

  work/vwf/font.bin     one 8-byte, 8x8, 1-bit, left-aligned bitmap per glyph (rows top to bottom, bit 7 = left)
  work/vwf/widths.bin   one byte of advance per glyph, in the same order
  work/vwf/charset.txt  the glyph order

The 1-bit form is what the blitter wants: a 2bpp VRAM tile is built from two such rows by writing the
same byte to both bitplanes (ink = colour 3, or colour 2 if the low plane is kept clear).

Golden renderer: `render_line()` composes a string into the 16-tile field exactly as the ROM routine must,
so the emulator output can be compared byte for byte instead of by eye.

    python -X utf8 tools/make_font_vwf.py
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "script"))
import font_drawings  # noqa: E402

OUT = ROOT / "work" / "vwf"
CORPUS = ROOT / "script" / "translations.txt"
DUMP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
SHEET = 0x2A * 0x4000 + 0x190B      # the game's font: 16 bytes per character code, both bitplanes the same

DIALOGUE, MENU = "light", "bold"
LINE_PX = 128            # 16 tiles: the field the engine already owns (E0..EF)
TILES = LINE_PX // 8


def charset() -> str:
    """Every character the corpus and the menu strings actually use, sorted by code."""
    used = set()
    for line in CORPUS.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and "\t" in line:
            used |= set(line.split("\t", 1)[1])
    used |= set(" ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?'-:/()+=<>")
    used -= set("&%*[]{}|")         # no game code draws them, and the table holds 254 glyphs with the kana
    used = {c for c in used if 0x20 <= ord(c) < 0x7F}
    used.add("♥")
    return "".join(sorted(used))


def parse(drawing: str) -> dict[str, tuple[list[int], int]]:
    out = {}
    for line in drawing.strip().splitlines():
        char, first, *rows = line.split()
        width = len(rows[0])
        if char in out or any(len(row) != width for row in rows) or width > 7 or int(first) + len(rows) > 8:
            raise ValueError(f"bad drawing of {char!r}")
        bits = [0] * 8
        for i, row in enumerate(rows, int(first)):
            bits[i] = int(row.translate({46: "0", 35: "1"}), 2) << 8 - width
        out[char] = (bits, width + 1)
    return out


def own_digit(number: int) -> tuple[list[int], int]:
    at = SHEET + (ord("0") + number) * 16
    rows = [DUMP.read_bytes()[at + 2 * y] for y in range(8)]
    ink = 0
    for row in rows:
        ink |= row
    left = 8 - ink.bit_length()
    width = ink.bit_length() - (ink & -ink).bit_length() + 1
    return [row << left & 0xFF for row in rows], width + 1


@lru_cache(None)
def glyphs(face: str = DIALOGUE) -> dict[str, tuple[list[int], int]]:
    """{character: (8 rows, advance)}"""
    table = parse({"light": font_drawings.LIGHT, "bold": font_drawings.BOLD}[face])
    table[" "] = ([0] * 8, font_drawings.SPACE)
    table["♥"] = (list(font_drawings.HEART), 8)
    if face == "bold":
        table.update({str(n): own_digit(n) for n in range(10)})
    missing = set(charset()) - set(table)
    if missing:
        raise ValueError(f"the {face} font lacks {''.join(sorted(missing))!r}")
    if face == DIALOGUE and table["."][1] != table[","][1]:
        raise ValueError("the word measuring code needs equal advances for the full stop and the comma")
    return table


def compose(line: str, table: dict[str, list[int]], widths: dict[str, int], start_pixel: int = 0) -> Image.Image:
    """The golden line: 128x8, one bit per pixel, exactly what the blitter must produce."""
    img = Image.new("1", (LINE_PX, 8), 0)
    pen = start_pixel
    for ch in line:
        if ch not in table:
            ch = " "
        rows = table[ch]
        for y in range(8):
            byte = rows[y]
            for bit in range(8):
                if byte & (0x80 >> bit):
                    x = pen + bit
                    if x < LINE_PX:
                        img.putpixel((x, y), 1)
        pen += widths[ch]
        if pen >= LINE_PX:
            break
    return img


def to_tiles(img: Image.Image) -> list[list[int]]:
    """1-bit image -> 16 GB 2bpp tiles (low plane = ink, high plane clear: colour 1/2/3 mapping)."""
    tiles = []
    for t in range(TILES):
        data = []
        for row in range(8):
            lo = 0
            for bit in range(8):
                if img.getpixel((t * 8 + bit, row)):
                    lo |= 0x80 >> bit
            data += [lo, lo]      # both planes set: colour 3 (white text on the box)
        tiles.append(data)
    return tiles


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cs = charset()
    table = {ch: glyphs()[ch][0] for ch in cs}
    widths = {ch: glyphs()[ch][1] for ch in cs}

    blob = bytearray()
    for ch in cs:
        blob += bytes(table[ch])
    (OUT / "font.bin").write_bytes(bytes(blob))
    (OUT / "widths.bin").write_bytes(bytes(widths[ch] for ch in cs))
    (OUT / "charset.txt").write_text(cs, encoding="utf-8")
    (OUT / "font.json").write_text(
        json.dumps({"font": DIALOGUE, "charset": cs,
                    "stride": 8, "line_px": LINE_PX,
                    "offsets": {ch: i * 8 for i, ch in enumerate(cs)}}, indent=1),
        encoding="utf-8",
    )

    print(f"{len(cs)} glyphs x 8 bytes = {len(blob)} bytes, widths {len(cs)} bytes")
    print(f"advance: mean {sum(widths.values()) / len(widths):.2f} px, "
          f"per 128 px line: ~{int(LINE_PX / (sum(widths[c] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ') / 26))} chars")

    # preview: three real lines, and the same text in raw tile bytes for the ROM test
    sample = ["The chest was empty. How odd... I shut it.",
              "Mel and Dio woke in the wizard tower.",
              "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,!?'-:"]
    lines = []
    for text in sample:
        img = compose(text, table, widths)
        lines.append(img)
        tiles = to_tiles(img)
        assert len(tiles) == TILES and all(len(t) == 16 for t in tiles)
    sheet = Image.new("1", (LINE_PX, 8 * len(lines) + 2 * (len(lines) - 1)), 0)
    for i, img in enumerate(lines):
        sheet.paste(img, (0, i * 10))
    sheet.convert("L").point(lambda v: 255 if v else 0).resize(
        (LINE_PX * 4, sheet.height * 4), Image.NEAREST).save(OUT / "golden.png")
    print("wrote work/vwf/golden.png, font.bin, widths.bin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
