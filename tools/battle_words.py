"""battle_words.py: "Level up!", "New skill!" and "Class master" after a battle, in English (D62).

The result screen loads one sheet of 60 sprite tiles, record 2A:690B: numbers, EXP, CP, GALD, three words in Japanese, and small
signs. The words are redrawn from script/battle_drawings.py. The new sheet goes uncompressed (record type 0) in bank A5, and the
only loader of the old one is pointed at it. The formats are described in docs/re/graphics.md.

    python -X utf8 tools/battle_words.py [out.png]     # check the build; with a file name, also draw the sheet
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "script"), str(ROOT / "tools")]

import battle_drawings as art  # noqa: E402
import title_art  # noqa: E402
from title_screen import offset, unpack  # noqa: E402

BANK, START = 0xA5, 0x4010
SHEET = (0x2A, 0x690B)
SITE = 0x2D347                                          # LD A,2A / CALL 06D9 / LD HL,690B
SHEET_TILES = 60
WIDTH, HEIGHT = 24, 16                                  # three 8x16 sprites
ROWS = (1, 9)                                           # y of the two words
EMPTY, BODY, OUTLINE = 0, 1, 3


def body(first):
    """Pixels of the letters of one picture."""
    pixels = set()
    for (word, x), y in zip(art.WORDS[first][1:], ROWS):
        for char in word:
            rows = art.VARIANTS.get((word, char), art.GLYPHS[char]).split("|")
            pixels |= {(x + dx, y + dy) for dy, row in enumerate(rows) for dx, dot in enumerate(row) if dot == "#"}
            x += len(rows[0]) + 1
        if x - 1 > WIDTH - 1:
            raise ValueError(f"battle words: {word} is {x - WIDTH} px too wide")
    return pixels


def draw(dump):
    """The 60 tiles with the English words."""
    tiles = bytearray(unpack(dump, *SHEET))
    if len(tiles) != SHEET_TILES * 16:
        raise ValueError("battle words: the sheet is not the original one")
    for first in art.WORDS:
        letters = body(first)
        line = {(x + dx, y + dy) for x, y in letters for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        for tile in range(WIDTH * HEIGHT // 64):
            left, top = tile // 2 * 8, tile % 2 * 8     # 8x16 sprites: upper tile, lower tile, next column
            rows = [[BODY if (x, y) in letters else OUTLINE if (x, y) in line else EMPTY for x in range(left, left + 8)]
                    for y in range(top, top + 8)]
            at = (first + tile) * 16
            tiles[at:at + 16] = title_art._pack_tile(rows)
    return bytes(tiles)


def edits(dump):
    """[(file offset, old bytes, new bytes)]"""
    tiles = draw(dump)
    size = len(tiles).to_bytes(2, "little")
    record = b"\0" + size + b"\0\0" + size + b"\0\0" + tiles
    load = lambda bank, address: bytes((0x3E, bank, 0xCD, 0xD9, 0x06, 0x21)) + address.to_bytes(2, "little")  # noqa: E731
    return [(offset(BANK, 0x4000), b"\0", bytes((BANK,))), (offset(BANK, START), bytes(len(record)), record),
            (SITE, load(*SHEET), load(BANK, START))]


def apply(rom, dump):
    changes = edits(dump)
    for at, old, _new in changes:
        if rom[at:at + len(old)] != old:
            raise ValueError(f"battle words: unexpected bytes at {at:06X}")
    for at, _old, new in changes:
        rom[at:at + len(new)] = new
    return {"bank": f"{BANK:02X}", "bytes": sum(len(new) for _at, _old, new in changes)}


def verify(built, dump):
    for at, _old, new in edits(dump):
        if built[at:at + len(new)] != new:
            raise ValueError(f"battle words: wrong bytes at {at:06X}")
    return len(art.WORDS)


def main():
    built, dump = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes(), title_art.ROM.read_bytes()
    if len(sys.argv) > 1:
        from PIL import Image
        tiles = draw(dump)
        image = Image.new("RGB", (SHEET_TILES // 2 * 8, 16))
        for tile in range(SHEET_TILES):
            for y, row in enumerate(title_art._tile_pixels(tiles[tile * 16:][:16])):
                for x, value in enumerate(row):
                    image.putpixel((tile // 2 * 8 + x, tile % 2 * 8 + y),
                                   ((208, 208, 160), (0, 200, 0), (250, 240, 0), (0, 0, 0))[value])
        image.resize((image.width * 5, image.height * 5), 0).save(sys.argv[1])
    print(f"build: carries {verify(built, dump)} English battle words")


if __name__ == "__main__":
    main()
