"""vwf_mock.py: the VWF proof - per-glyph integer advances, 1:1, plus the page-count argument.

Simulates the renderer the VWF patch would install: a 1-byte advance table per glyph, glyphs
positioned by a running pen, two lines of 144 px, word wrap in pixels. It is verified against
the fonts' own layout (table-driven output must match a single `draw.text` call pixel for
pixel), then measures the whole dialogue corpus against the shipped 16-glyph wrap.

Writes work/vwf_mock.png; the committed copy is docs/screenshots/47_vwf_font_mock.png.

    python -X utf8 tools/research/vwf_mock.py
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT.parent / "fonts"
ROM = ROOT / "build" / "topnd_en.gbc"
CORPUS = ROOT / "script" / "translations.txt"
OUT = ROOT / "work" / "vwf_mock.png"
FONT_BASE = 0xA990B            # the shipped sheet: 16 bytes per code, indexed by byte
BOX_W = 144                    # usable line width: 20-tile box, text from column 2
ZOOM = 3
CHARSET = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,!?'-:/()&%+*=<>\""

# (label, path, size) - the VWF shortlist: a crisp size with 5-7 px caps and a gain on 16/line
SHORTLIST = [
    ("m3x6 16px", "m3x6.ttf", 16),
    ("Pixuf 8px", "Pixuf.ttf", 8),
    ("Blocky Pixel 12px", "BlockyPixel.ttf", 12),
    ("Micro Pixel 9px", "MicroPixel.ttf", 9),
    ("Chibi Mono 11px", "ChibiMono.ttf", 11),
    ("Undead Pixel 8px", "UndeadPixelLight8/Undead Pixel 8.ttf", 8),
    ("Canned Pixels 10px", "CannedPixels.ttf", 10),
    ("Pixel Sans 11px", "PixelSans.ttf", 11),
]


def load_corpus() -> list[str]:
    """One string per row, tokens stripped, the author's '|' page breaks reflowed to spaces."""
    rows = []
    for line in CORPUS.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or "\t" not in line:
            continue
        text = re.sub(r"\{[0-9A-Fa-f]+\}|<[0-9A-Fa-f]+>", "", line.split("\t", 1)[1])
        rows.append(" ".join(seg for seg in text.split("|") if seg.strip()))
    return rows


def width_table(fnt: ImageFont.FreeTypeFont) -> dict[str, int]:
    """The 1-byte-per-glyph advance table the ROM would carry (the font's own advances)."""
    table = {c: max(1, round(fnt.getlength(c))) for c in CHARSET}
    table[" "] = max(2, table[" "])       # never let a word gap vanish
    return table


def wrap(text: str, table: dict[str, int], limit: int = BOX_W) -> list[str]:
    """Greedy word wrap in pixels; a word wider than a line is split by glyph."""
    def w(s: str) -> int:
        return sum(table.get(c, 6) for c in s)

    out: list[str] = []
    cur = ""
    for word in text.split(" "):
        trial = f"{cur} {word}".strip()
        if w(trial) <= limit:
            cur = trial
            continue
        if cur:
            out.append(cur)
        while w(word) > limit and len(word) > 1:
            cut = len(word)
            while cut > 1 and w(word[:cut]) > limit:
                cut -= 1
            out.append(word[:cut])
            word = word[cut:]
        cur = word
    if cur:
        out.append(cur)
    return out


def shipped_glyph(rom: bytes, code: int) -> Image.Image:
    """One shipped glyph, as a 1-bit 8x8 tile (the baseline row of the mock)."""
    img = Image.new("1", (8, 8), 0)
    px = img.load()
    for r in range(8):
        lo, hi = rom[FONT_BASE + code * 16 + r * 2], rom[FONT_BASE + code * 16 + r * 2 + 1]
        for b in range(8):
            if ((lo >> (7 - b)) & 1) | (((hi >> (7 - b)) & 1) << 1):
                px[b, r] = 1
    return img


def verify(fnt: ImageFont.FreeTypeFont, table: dict[str, int], text: str) -> int:
    """Pixels that differ between a single text() call and pen-positioned glyphs."""
    a = Image.new("L", (400, 20), 0)
    ImageDraw.Draw(a).text((0, 0), text, font=fnt, fill=255)
    b = Image.new("L", (400, 20), 0)
    d = ImageDraw.Draw(b)
    x = 0
    for ch in text:
        d.text((x, 0), ch, font=fnt, fill=255)
        x += table.get(ch, 6)
    bin_ = lambda im: im.point(lambda v: 255 if v > 127 else 0)  # noqa: E731
    return ImageChops.difference(bin_(a), bin_(b)).histogram()[255]


def main() -> None:
    rom = ROM.read_bytes()
    rows = load_corpus()
    glyphs = sum(len(t) for t in rows)

    shipped = {c: 9 for c in CHARSET}
    pages_now = sum(math.ceil(max(1, len(wrap(t, shipped))) / 2) for t in rows)
    print(f"corpus: {len(rows)} rows, {glyphs} glyphs | {pages_now} pages at 16x2 (reflowed)")
    print(f"\n{'font':22} {'adv':>5} {'/line':>6} {'pages':>6}  vs now  mismatch")
    print("-" * 62)

    panels = [("shipped ROM font 8px (16/line)", None, shipped)]
    for label, rel, size in SHORTLIST:
        fnt = ImageFont.truetype(str(FONTS / rel), size)
        table = width_table(fnt)
        pages = sum(math.ceil(max(1, len(wrap(t, table))) / 2) for t in rows)
        mean_adv = sum(table[c] for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ") / 26
        bad = verify(fnt, table, "THE CHEST WAS EMPTY. HOW ODD... I SHUT IT.")
        print(
            f"{label:22} {mean_adv:5.2f} {int(BOX_W / mean_adv):6d} {pages:6d}  "
            f"{100 * (pages - pages_now) / pages_now:+5.0f}%  {bad:>7}"
        )
        panels.append((label, fnt, table))

    long_rows = [t for t in rows if 100 <= len(t) <= 140 and " " in t]
    sample = max(long_rows, key=len) if long_rows else "THE CHEST WAS EMPTY. HOW ODD... I SHUT IT."

    def draw_lines(fnt, table) -> Image.Image:
        img = Image.new("1", (160, 18), 0)
        d = ImageDraw.Draw(img)
        if fnt is None:                      # baseline: the shipped 9 px advance
            for i, ln in enumerate(wrap(sample, table)[:2]):
                for j, ch in enumerate(ln):
                    if ch != " ":
                        img.paste(shipped_glyph(rom, ord(ch)), (j * 9, i * 8))
        else:
            for i, ln in enumerate(wrap(sample, table)[:2]):
                x = 0
                for ch in ln:
                    d.text((x, i * 8 - 1), ch, font=fnt, fill=1)
                    x += table.get(ch, 6)
        return img

    h = len(panels) * (18 * ZOOM + 18) + 36
    sheet = Image.new("L", (160 * ZOOM + 8, h), 0)
    d = ImageDraw.Draw(sheet)
    lbl = ImageFont.truetype(str(FONTS / "PixelSans.ttf"), 10)
    d.text((4, 4), f'VWF mock, 1:1 at {ZOOM}x - same string: "{sample[:60]}..."', font=lbl, fill=230)
    y = 30
    for label, fnt, table in panels:
        d.text((4, y), label, font=lbl, fill=190)
        big = draw_lines(fnt, table).convert("L").point(lambda v: 255 if v else 0)
        d.rectangle((3, y + 13, 3 + 160 * ZOOM, y + 13 + 18 * ZOOM), outline=90)
        sheet.paste(big.resize((160 * ZOOM, 18 * ZOOM), Image.NEAREST), (4, y + 14))
        y += 18 * ZOOM + 18
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print(f"\nwrote {OUT.relative_to(ROOT)} ({sheet.width}x{sheet.height}); sample {len(sample)} chars")


if __name__ == "__main__":
    sys.exit(main())
