"""story_card.py: "And then... thirteen years went by..." after the opening credits, in English (D66).

The card is a picture, not text: record 17:7BE9, 16 x 8 tiles, white letters on black. The English one is drawn with the bold
font of the menus and goes uncompressed (record type 0) in bank A5, behind the battle words; the only loader of the old one is
pointed at it. The formats are described in docs/re/graphics.md.

    python -X utf8 tools/story_card.py [out.png]     # check the build; with a file name, also draw the card
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "script"), str(ROOT / "tools")]

import font_drawings  # noqa: E402
import title_art  # noqa: E402
from make_font_vwf import parse  # noqa: E402
from title_screen import offset, unpack  # noqa: E402

BANK, START = 0xA5, 0x4500                              # the battle words end before this
CARD = (0x17, 0x7BE9)
SITE = 0x13038                                          # LD A,17 / CALL 06D9 / LD HL,7BE9
COLUMNS, ROWS = 16, 8
INK, PAPER = 0, 3
SPACE, GAP = 5, 1                                       # pixels between words, and added between letters
LINES = (("And then...", 4, 5), ("thirteen years", 16, 29), ("went by...", 40, 53))      # text, x, y; stepped as in Japanese


def draw(dump):
    """The 128 tiles of the card."""
    if len(unpack(dump, *CARD)) != COLUMNS * ROWS * 16:
        raise ValueError("story card: the picture is not the original one")
    font = parse(font_drawings.BOLD)
    canvas = [[PAPER] * (COLUMNS * 8) for _ in range(ROWS * 8)]
    for text, x, y in LINES:
        for char in text:
            if char == " ":
                x += SPACE
                continue
            rows, advance = font[char]
            for dy, bits in enumerate(rows):
                for dx in range(8):
                    if bits & 0x80 >> dx:
                        canvas[y + dy][x + dx] = INK
            x += advance + GAP
        if x > COLUMNS * 8:
            raise ValueError(f"story card: {text!r} is {x - COLUMNS * 8} px too wide")
    return b"".join(bytes(title_art._pack_tile([row[x:x + 8] for row in canvas[y:y + 8]]))
                    for y in range(0, ROWS * 8, 8) for x in range(0, COLUMNS * 8, 8))


def edits(dump):
    """[(file offset, old bytes, new bytes)]"""
    tiles = draw(dump)
    size = len(tiles).to_bytes(2, "little")
    record = b"\0" + size + b"\0\0" + size + b"\0\0" + tiles
    load = lambda bank, address: bytes((0x3E, bank, 0xCD, 0xD9, 0x06, 0x21)) + address.to_bytes(2, "little")  # noqa: E731
    return [(offset(BANK, START), bytes(len(record)), record), (SITE, load(*CARD), load(BANK, START))]


def apply(rom, dump):
    changes = edits(dump)
    if rom[offset(BANK, 0x4000)] != BANK:
        raise ValueError("story card: apply battle_words first, it writes the bank's id")
    for at, old, _new in changes:
        if rom[at:at + len(old)] != old:
            raise ValueError(f"story card: unexpected bytes at {at:06X}")
    for at, _old, new in changes:
        rom[at:at + len(new)] = new
    return {"bank": f"{BANK:02X}", "bytes": sum(len(new) for _at, _old, new in changes)}


def verify(built, dump):
    for at, _old, new in edits(dump):
        if built[at:at + len(new)] != new:
            raise ValueError(f"story card: wrong bytes at {at:06X}")
    return len(LINES)


def main():
    dump = title_art.ROM.read_bytes()
    if len(sys.argv) > 1:
        from PIL import Image
        tiles = draw(dump)
        image = Image.new("L", (COLUMNS * 8, ROWS * 8))
        for tile in range(COLUMNS * ROWS):
            for y, row in enumerate(title_art._tile_pixels(tiles[tile * 16:][:16])):
                for x, value in enumerate(row):
                    image.putpixel((tile % COLUMNS * 8 + x, tile // COLUMNS * 8 + y), 255 - value * 85)
        image.resize((image.width * 5, image.height * 5), 0).save(sys.argv[1])
    print(f"build: carries {verify((ROOT / 'build' / 'topnd_en_vwf.gbc').read_bytes(), dump)} English card lines")


if __name__ == "__main__":
    main()
