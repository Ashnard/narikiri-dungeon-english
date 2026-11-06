"""make_font4.py: build a packed 4px-advance font table and prove it renders.

The renderer's display-list executor hard-codes ROM bank 0x2A for glyph copies (`ld a,0x2A; ld [0x2100],a` at 0x15F8), so
a replacement font must live in bank 0x2A. Only **321 bytes** are free there (at bank address 0x583A), which rules out
8 bytes per glyph for the 49-character set. So each glyph is stored **nibble-packed: 4 bytes, two 4px rows per byte**
(high nibble = upper row, low nibble = lower row).

Glyph source is m3x6 at its native size 16, where it measures a 4.0px advance and 6-7px height - the same height as the
current font, which is what makes 4px legible rather than a downgrade.

    python -X utf8 tools/make_font4.py
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]   # tools/ -> fan-translation-template
FONTS = ROOT.parent / "fonts"                # -> workspace fonts/
OUT = ROOT / "work" / "font4"
SIZE = 16
CELL_W = 4
CHARSET = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,!?()+=/:<>"


def glyph_rows(ch, font):
    """8 rows of 4-bit masks, vertically centred in an 8px cell."""
    big = Image.new("1", (48, 48), 0)
    ImageDraw.Draw(big).text((8, 8), ch, font=font, fill=1)
    box = big.getbbox()
    if not box:
        return [0] * 8
    glyph = big.crop(box)
    if glyph.width > CELL_W:
        # squeeze only the over-wide glyphs (M/W reach 5px) rather than dropping pixels from one side
        glyph = glyph.resize((CELL_W, glyph.height), Image.NEAREST)
    top = max(0, (8 - glyph.height) // 2)
    cell = Image.new("1", (8, 8), 0)
    cell.paste(glyph, (0, top))
    rows = []
    for y in range(8):
        bits = 0
        for x in range(CELL_W):
            if cell.getpixel((x, y)):
                bits |= 1 << (CELL_W - 1 - x)
        rows.append(bits)
    return rows


def pack(rows):
    """Two 4px rows per byte: row0 in the high nibble, row1 in the low nibble."""
    out = []
    for i in range(0, 8, 2):
        out.append(((rows[i] & 0x0F) << 4) | (rows[i + 1] & 0x0F))
    return out


def unpack(data):
    rows = []
    for byte in data:
        rows.append((byte >> 4) & 0x0F)
        rows.append(byte & 0x0F)
    return rows


def art(rows, width=CELL_W):
    return ["".join("#" if rows[y] & (1 << (width - 1 - x)) else "." for x in range(width)) for y in range(8)]


def compose(a_rows, b_rows):
    """One 16-byte tile holding two 4px glyphs, exactly as the ROM copy would emit it."""
    return [((a_rows[r] & 0x0F) << 4) | (b_rows[r] & 0x0F) for r in range(8)]


def preview(text, table, blob):
    """Render a line from the packed table alone - the same bytes that would go into the ROM."""
    tiles = []
    for i in range(0, len(text), 2):
        a = unpack(blob[table[text[i]]:table[text[i]] + 4])
        b = unpack(blob[table[text[i + 1]]:table[text[i + 1]] + 4]) if i + 1 < len(text) else [0] * 8
        tiles.append(compose(a, b))
    img = Image.new("1", (len(tiles) * 8, 8), 0)
    for t, tile in enumerate(tiles):
        for y in range(8):
            for x in range(8):
                if tile[y] & (0x80 >> x):
                    img.putpixel((t * 8 + x, y), 1)
    img.convert("L").point(lambda v: 255 if v else 0).resize(
        (img.width * 4, img.height * 4), Image.NEAREST
    ).save(OUT / "line4px.png")
    print(f"preview: {len(text)} chars in {len(tiles)} tiles -> {(OUT / 'line4px.png').relative_to(ROOT)}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(FONTS / "m3x6.ttf"), SIZE)

    table = {}
    blob = bytearray()
    for ch in CHARSET:
        packed = pack(glyph_rows(ch, font))
        table[ch] = list(blob[:0])  # placeholder to keep the order obvious
        table[ch] = blob.__len__()
        blob += bytes(packed)

    (OUT / "font4.bin").write_bytes(bytes(blob))
    (OUT / "font4.json").write_text(
        json.dumps({"charset": CHARSET, "stride": 4, "offset": table}, indent=1), encoding="utf-8")

    print(f"charset {len(CHARSET)} glyphs, 4 bytes each = {len(blob)} bytes (fits the 321-byte gap: "
          f"{'yes' if len(blob) <= 321 else 'NO'})")
    print("wrote", (OUT / "font4.bin").relative_to(ROOT))

    # round-trip proof: unpack straight from the stored bytes
    for ch in "ACHM W":
        idx = table[ch]
        rows = unpack(blob[idx:idx + 4])
        print(f"--- {ch!r} from the table")
        for line in art(rows):
            print("   ", line)

    preview("A CHILD HOLDS GREAT PROMISE", table, blob)


if __name__ == "__main__":
    main()
