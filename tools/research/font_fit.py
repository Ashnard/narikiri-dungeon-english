"""font_fit.py: score candidate fonts against the GBC text box's hard constraints.

The box gives 144 px of usable width per line (18 tiles of 8 px, text starting at column 2) and 8 px of height per
glyph tile. Two things decide whether a font is usable:

  * cap height must fit 8 px with a row or two to spare - a 20 px display font is simply out of range;
  * ink width decides the advance. A 4 px advance puts exactly two glyphs in one 8x8 tile, which doubles capacity
    (36 chars a line, 72 a page) WITHOUT a variable-width renderer. That needs ink <= 3 px so each glyph keeps a gap.

Anything with ink > 3 px can still work at an 8 px advance (one glyph per tile, 18 chars a line) but gains nothing.

    python -X utf8 tools/research/font_fit.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT.parent / "fonts"
SAMPLE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
BOX_W = 144


def measure(path, size):
    try:
        font = ImageFont.truetype(str(path), size)
    except Exception as exc:                      # noqa: BLE001 - report and skip
        return None, str(exc)
    widths, heights = [], []
    for ch in SAMPLE:
        img = Image.new("L", (size * 3, size * 3), 0)
        ImageDraw.Draw(img).text((size, size), ch, font=font, fill=255)
        bbox = img.getbbox()
        if not bbox:
            continue
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    if not widths:
        return None, "no glyphs rendered"
    return (min(widths), max(widths), sum(widths) / len(widths), max(heights)), None


def main():
    rows = []
    for path in sorted(FONTS.rglob("*.ttf")):
        # cap height should land at 6-7 px; try a range of point sizes and keep the best fit
        best = None
        for size in range(4, 26):
            stats, err = measure(path, size)
            if stats is None:
                break
            lo, hi, mean, tall = stats
            if tall <= 7:
                best = (size, lo, hi, mean, tall)
        if not best:
            continue
        size, lo, hi, mean, tall = best
        fits4 = hi <= 3
        adv = 4 if fits4 else 8
        rows.append((fits4, -tall, path.name, size, lo, hi, mean, tall, BOX_W // adv, (BOX_W // adv) * 2))
    rows.sort()
    print(f"{'font':46s} {'pt':>3s} {'ink':>7s} {'h':>2s} {'adv':>3s} {'line':>4s} {'page':>4s}")
    for fits4, _, name, size, lo, hi, mean, tall, line, page in rows:
        adv = 4 if fits4 else 8
        flag = "  <-- 2 per tile" if fits4 else ""
        print(f"{name[:46]:46s} {size:3d} {lo}-{hi} ({mean:4.1f}) {tall:2d} {adv:3d} {line:4d} {page:4d}{flag}")
    print("\nbaseline: the shipped font is 8 px advance -> 18 chars a line, 36 a page")


if __name__ == "__main__":
    main()
