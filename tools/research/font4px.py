"""font4px.py: build a 4px-advance font (8 bytes per glyph) and preview two-glyphs-per-tile composition.

The renderer copies one 16-byte 8x8 tile per character from the font at 0xA990B (16 bytes per code, bank 0x2A). For a
4px advance, two glyphs must share one 16-byte tile: a 4px glyph is 8 rows x 1 byte, so two of them interleave row by row
into exactly 16 bytes.

Glyphs are placed by their own bounding box rather than a guessed baseline - the first attempt clipped them and made the
result look far worse than the font actually is.

    python -X utf8 tools/research/font4px.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT.parent / "fonts"
OUT = ROOT / "work" / "fontpreview"
TEXT = "A CHILD HOLDS GREAT PROMISE"
LINE_CHARS = 36               # 18 tiles x 2 glyphs


def glyph_rows(ch, font, width=4):
    """Rasterise one glyph and return 8 row bitmasks at the given pixel width, vertically centred."""
    big = Image.new("1", (32, 32), 0)
    ImageDraw.Draw(big).text((8, 8), ch, font=font, fill=1)
    box = big.getbbox()
    if not box:
        return [0] * 8
    glyph = big.crop(box)
    # fit into the cell: scale down if too wide, never up
    if glyph.width > width:
        glyph = glyph.resize((width, max(1, glyph.height * width // glyph.width)), Image.NEAREST)
    top = max(0, (8 - glyph.height) // 2)
    img = Image.new("1", (8, 8), 0)
    img.paste(glyph, (0, top))
    rows = []
    for y in range(8):
        bits = 0
        for x in range(width):
            if img.getpixel((x, y)):
                bits |= 1 << (width - 1 - x)
        rows.append(bits)
    return rows


def render_line(text, font, width=4):
    tiles = []
    for i in range(0, len(text), 2):
        a = glyph_rows(text[i], font, width)
        b = glyph_rows(text[i + 1], font, width) if i + 1 < len(text) else [0] * 8
        shift = 8 - width
        tiles.append([(a[r] << shift) | (b[r] & ((1 << shift) - 1)) for r in range(8)])
    img = Image.new("1", (len(tiles) * 8, 8), 0)
    for t, tile in enumerate(tiles):
        for y in range(8):
            for x in range(8):
                if tile[y] & (0x80 >> x):
                    img.putpixel((t * 8 + x, y), 1)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(FONTS / "m3x6.ttf"), 16)

    widths, heights = [], []
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        big = Image.new("1", (32, 32), 0)
        ImageDraw.Draw(big).text((8, 8), ch, font=font, fill=1)
        box = big.getbbox()
        if box:
            widths.append(box[2] - box[0])
            heights.append(box[3] - box[1])
    print(f"m3x6 size 16: ink {min(widths)}-{max(widths)}px, height {min(heights)}-{max(heights)}px")
    print(f"fits a 4px slot: {'yes' if max(widths) <= 4 else 'NO'}")

    lines = [TEXT[i:i + LINE_CHARS] for i in range(0, len(TEXT), LINE_CHARS)]
    imgs = [render_line(l, font) for l in lines]
    width = max(i.width for i in imgs)
    sheet = Image.new("1", (width, len(imgs) * 12), 0)
    y = 0
    for i in imgs:
        sheet.paste(i, (0, y))
        y += 12
    sheet.convert("L").point(lambda v: 255 if v else 0).resize(
        (sheet.width * 4, sheet.height * 4), Image.NEAREST
    ).save(OUT / "fourpx.png")
    print("wrote", OUT / "fourpx.png")


if __name__ == "__main__":
    main()
