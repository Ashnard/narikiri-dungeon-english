"""font4px.py: build a 4px-advance font (8 bytes per glyph) and preview two-glyphs-per-tile composition.

The renderer copies one 16-byte 8x8 tile per character from the font at 0xA990B (16 bytes per code, bank 0x2A). For a
4px advance, two glyphs must share one 16-byte tile: a 4px glyph is 8 rows x 1 byte, so two of them interleave row by row
into exactly 16 bytes. That is the composition this previews.

Glyph source: m3x6.ttf at its design size, which measures 2-3px ink and 4-5px tall - narrow enough for a 4px slot, unlike
the condensed pack whose M and W are 6px wide.

    python -X utf8 tools/research/font4px.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT.parent / "fonts"
OUT = ROOT / "work" / "fontpreview"
SIZE = 8                      # m3x6's design size
TEXT = "A CHILD HOLDS GREAT PROMISE"
LINE_CHARS = 36               # 18 tiles x 2 glyphs


def glyph8(ch, font):
    """One 4px glyph as 8 row bytes, low nibble used, baseline at the bottom of the 8px cell."""
    img = Image.new("1", (8, 8), 0)
    ImageDraw.Draw(img).text((0, 2), ch, font=font, fill=1)
    rows = []
    for y in range(8):
        bits = 0
        for x in range(4):
            if img.getpixel((x, y)):
                bits |= 0x0F >> x if False else (1 << (3 - x))
        rows.append(bits)
    return rows


def render_line(text, font):
    """Render as 16-byte tiles, two glyphs each, and report the pixels."""
    tiles = []
    for i in range(0, len(text), 2):
        a = glyph8(text[i], font)
        b = glyph8(text[i + 1], font) if i + 1 < len(text) else [0] * 8
        tile = [(a[r] << 4) | (b[r] & 0x0F) for r in range(8)]
        tiles.append(tile)
    img = Image.new("1", (len(tiles) * 8, 8), 0)
    for t, tile in enumerate(tiles):
        for y in range(8):
            for x in range(8):
                if tile[y] & (0x80 >> x):
                    img.putpixel((t * 8 + x, y), 1)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(FONTS / "m3x6.ttf"), SIZE)

    # measure the glyphs so the choice is evidence-based rather than assumed
    widths, heights = [], []
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        img = Image.new("1", (16, 16), 0)
        ImageDraw.Draw(img).text((2, 2), ch, font=font, fill=1)
        box = img.getbbox()
        if box:
            widths.append(box[2] - box[0])
            heights.append(box[3] - box[1])
    print(f"m3x6 at size {SIZE}: ink {min(widths)}-{max(widths)}px, height {min(heights)}-{max(heights)}px")
    print(f"fits a 4px slot: {'yes' if max(widths) <= 4 else 'NO'}")

    # two lines of 36 characters = what a 4px advance would give in the 18-tile box
    lines = [TEXT[i:i + LINE_CHARS] for i in range(0, len(TEXT), LINE_CHARS)]
    imgs = [render_line(l, font) for l in lines]
    width = max(i.width for i in imgs)
    sheet = Image.new("1", (width, sum(i.height for i in imgs) + 4), 0)
    y = 0
    for i in imgs:
        sheet.paste(i, (0, y))
        y += i.height + 4
    sheet.convert("L").point(lambda v: 255 if v else 0).resize(
        (sheet.width * 4, sheet.height * 4), Image.NEAREST
    ).save(OUT / "fourpx.png")
    print("wrote", OUT / "fourpx.png")
    for n, l in enumerate(lines, 1):
        print(f"  line {n}: {l}")


if __name__ == "__main__":
    main()
