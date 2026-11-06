"""font_preview_sheet.py: render candidate fonts at 1x inside the real 144 px text width.

Numbers alone cannot say whether a 3 px font is readable on a 160x144 screen, so this draws the same sentence in each
candidate at the advance that font would actually use, cropped to the box's usable width, and upscales 3x with
nearest-neighbour so the actual pixels are visible.

The baseline row is the font currently shipped, read out of the ROM at its 8 px advance.

    python -X utf8 tools/research/font_preview_sheet.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

FONTS = ROOT.parent / "fonts"
OUT = ROOT / "work" / "fontpreview"
TEXT = "A CHILD HOLDS GREAT PROMISE"
WIDTH = 144
ROM_FONT = 0xA990B

# (label, path, point size, advance in px)
CANDIDATES = [
    ("m3x6 @4px", FONTS / "m3x6.ttf", 8, 4),
    ("Not Jam Novel 16 @4px", FONTS / "NotJamNovel13" / "Not Jam Novel 16.ttf", 7, 4),
    ("Undead Pixel 8 @4px", FONTS / "UndeadPixelLight8" / "Undead Pixel 8.ttf", 6, 4),
    ("Not Jam Mono Clean 16 @5px", FONTS / "NotJamMonoClean13" / "Not Jam Mono Clean 16.ttf", 9, 5),
    ("Not Jam Laika 14 @5px", FONTS / "NotJamLaika11" / "Not Jam Laika 14.ttf", 9, 5),
    ("Bore Blasters All Caps @8px", FONTS / "BoreBlasters16" / "Bore Blasters All Caps 16.ttf", 9, 8),
]


def draw_rom_font(draw, x0, y0, text, rom):
    """Draw with the game's own 7 px bold font, one 8 px tile per glyph."""
    for i, ch in enumerate(text):
        code = ord(ch)
        tile = rom[ROM_FONT + code * 16:ROM_FONT + code * 16 + 16]
        for y in range(8):
            lo, hi = tile[y * 2], tile[y * 2 + 1]
            for x in range(8):
                bit = ((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1)
                if bit:
                    draw.point((x0 + i * 8 + x, y0 + y), fill=255)


def render(path, size, advance, text):
    """Draw on a 1-bit image so pixel fonts are not antialiased into mush.

    These are pixel fonts: rendered through a greyscale surface they come out soft and unreadable, which would make every
    candidate look worse than it is. Mode '1' forces hard edges at the font's own pixel grid.
    """
    font = ImageFont.truetype(str(path), size)
    img = Image.new("1", (WIDTH, 8), 0)
    draw = ImageDraw.Draw(img)
    x = 0
    for ch in text:
        draw.text((x, 0), ch, font=font, fill=1)
        x += advance
        if x >= WIDTH:
            break
    return img.convert("L").point(lambda v: 255 if v else 0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rom = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    rows = []
    base = Image.new("L", (WIDTH, 8), 0)
    draw_rom_font(ImageDraw.Draw(base), 0, 0, TEXT[: WIDTH // 8], rom)
    rows.append(("shipped font @8px", base))
    for label, path, size, adv in CANDIDATES:
        if not path.is_file():
            print("missing", path)
            continue
        rows.append((label, render(path, size, adv, TEXT)))

    pad = 4
    sheet = Image.new("L", (WIDTH + 8, len(rows) * (8 + pad * 2 + 8)), 40)
    y = 0
    for label, img in rows:
        sheet.paste(img.point(lambda v: 255 if v else 0), (4, y + 8))
        y += 8 + pad * 2 + 8

    labels = [label for label, _ in rows]
    big = sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).convert("RGB")
    big.save(OUT / "sheet.png")
    print("wrote", OUT / "sheet.png")
    for i, label in enumerate(labels):
        print(f"row {i}: {label}")


if __name__ == "__main__":
    main()
