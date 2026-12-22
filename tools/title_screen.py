"""title_screen.py: the English title screen of the main build (D59). The drawings are in script/title_drawings.py.

The logo keeps the cells of the Japanese one, so its map and slide-in stay as they are. These change:

  logo and red box   record 41:795C, 112 tiles from 38. Also used by a second screen (bank 0C)
  tree over the logo record 3C:4CF2, 24 sprites with a hole in the shape of the logo; the hole is cut anew from the tree
  colours            palette map 40:7FCC and palettes 4-6: every word is shaded from light to deep (D60)
  copyright lines    records 41:7F18, 3D:7D46 and 3D:7E3B; the artist's name needs 11 tiles in its row instead of 7

New copies go uncompressed (record type 0) in bank A2 and the loaders are pointed at them. The red box comes from
tools/title_art.py, which has already changed it in the 2 MiB base. Formats: docs/re/graphics.md.

    python -X utf8 tools/title_screen.py [out.png]     # check the build; with a file name, also draw the logo and strip
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "script"), str(ROOT / "tools")]

import title_art  # noqa: E402
import title_drawings as art  # noqa: E402

BANK = 0xA2
START = 0x4010
WHITE, ORANGE, TEAL, BLACK = range(4)
TOP = 16                                                # screen y of map row 15
LOGO_FIRST = 0x38                                       # the all-black tile
# (map row - 15, first column, first tile, count)
LOGO_ROWS = ((0, 1, 0x39, 10), (1, 1, 0x43, 14), (2, 1, 0x51, 14), (3, 1, 0x5F, 18), (4, 5, 0x71, 14), (5, 5, 0x7F, 15))
BOX_ROWS = ((6, 5, 0x8E, 13), (7, 6, 0x9B, 12))
BOX_TOP = 67                                            # screen y of the red box's upper edge
MARK = (148, 56, 160, 64)                               # the registered sign, kept from the original

TREE = (0x3C, 0x4001)                                   # the tree's own tiles
TREE_X = 104
TREE_ROWS = ((143, 144, 145, 146, 147, 0), (148, 149, 150, 151, 0, 0), (0, 155, 156, 157, 0, 0),
             (0, 171, 172, 173, 174, 175), (0, 187, 188, 189, 190, 191), (154, 203, 204, 205, 206, 207),
             (170, 219, 220, 221, 222, 0), (186, 160, 161, 162, 163, 0))

STRIP_WIDTH = 160
OLD_LINE = ((0x3D, 0x7D46), (0x3D, 0x7E3B))             # tiles 08-1D and 21-32
NAME_TILES, LEFT = 11, 10                               # tiles of the name; columns of each lower row in the first group

# loader sites: file offset of `ld a,bank / call 06D9 / ld hl,address` -> picture
SITES = {0x2A4EC: ("logo", 0x41, 0x795C), 0x3314A: ("logo", 0x41, 0x795C), 0x2A284: ("tree", 0x3C, 0x4CF2),
         0x2A31D: ("colours", 0x40, 0x7FCC), 0x2A2EE: ("palettes", 0x3F, 0x7FAE),
         0x2A25A: ("strip1", 0x41, 0x7F18), 0x2A268: ("strip2", 0x3D, 0x7D46), 0x2A4FA: ("strip3", 0x3D, 0x7E3B)}
# the strip's map: column counts and first tiles; the size of the late copy of its right half; its palette cells
CODE = ((0x2A424, "21009C06073E01", "21009C060B3E01"), (0x2A42E, "21209C060B3E08", "21209C060A3E0C"),
        (0x2A438, "21409C060B3E13", "21409C060A3E16"), (0x2A442, "212B9C06093E21", "212A9C060A3E21"),
        (0x2A44C,"214B9C06093E2A", "214A9C060A3E2B"), (0x2A21C, "012001", "014001"),
        (0x2A356, "21009C0107003E03", "21009C010B003E03"), (0x2A2F9, "010800", "012000"))
SHADE_PALETTE = 4                                       # background palettes 4-6, which the title does not use


def offset(bank, address):
    return bank * 0x4000 + address - 0x4000


def unpack(rom, bank, address):
    """The output of a graphics record (type 0 or 1)."""
    at = offset(bank, address)
    kind, length, at = rom[at], rom[at + 1] | rom[at + 2] << 8, at + 9
    if kind == 0:
        return bytes(rom[at:at + length])
    if kind != 1:
        raise ValueError(f"{bank:02X}:{address:04X}: record type {kind}")
    ring, write, end, out, left, mask = title_art.prepass(), 0xFEE, at + length, bytearray(), 0, 0
    while at < end:
        if not left:
            mask, at, left = rom[at], at + 1, 8
        if mask & 1:
            values, at = [rom[at]], at + 1
            read = None
        else:
            read, count, at = rom[at] | (rom[at + 1] >> 4) << 8, (rom[at + 1] & 15) + 3, at + 2
            values = range(count)
        for value in values:
            if read is not None:
                value, read = ring[read], (read + 1) & 0xFFF
            out.append(value)
            ring[write] = value
            write = (write + 1) & 0xFFF
        mask, left = mask >> 1, left - 1
    return bytes(out)


def put(canvas, tile, x, y):
    for dy, row in enumerate(title_art._tile_pixels(tile)):
        for dx, value in enumerate(row):
            canvas[x + dx, y + dy] = value


def cut(canvas, x, y, empty):
    return title_art._pack_tile([[canvas.get((x + dx, y + dy), empty) for dx in range(8)] for dy in range(8)])


def logo_canvas(tiles, rows=LOGO_ROWS + BOX_ROWS):
    """Screen pixels of the logo from the 112 tiles of its record."""
    canvas = {}
    for row, column, first, count in rows:
        for i in range(count):
            put(canvas, tiles[(first + i - LOGO_FIRST) * 16:][:16], (column + i) * 8, TOP + row * 8)
    return canvas


def letters():
    """Screen pixels of the letters' bodies."""
    body = set()
    for glyphs, y, word in art.LOGO:
        for letter, x in word:
            rows = []
            for row in glyphs[letter].split():
                row, _, times = row.partition("*")
                rows += [row] * int(times or 1)
            body |= {(x + dx, y + dy) for dy, row in enumerate(rows) for dx, dot in enumerate(row) if dot == "#"}
    return body


def draw_colours(dump):
    """(palette map of the logo, palettes 3-6): each word goes from light to deep over its three rows of tiles."""
    cells = bytearray(unpack(dump, 0x40, 0x7FCC))
    for row, column, _first, count in LOGO_ROWS:
        at = row * 19 + column - 1                      # the map: 19 cells a row from column 1, no header
        cells[at:at + count] = bytes((SHADE_PALETTE + row % len(art.SHADES),)) * count
    at = offset(0x3F, 0x7FAE)
    palettes = bytearray(dump[at:at + 8])
    for outline, body in art.SHADES:
        for red, green, blue in ((31, 31, 31), outline, body, (0, 0, 0)):
            palettes += (red | green << 5 | blue << 10).to_bytes(2, "little")
    return bytes(cells), bytes(palettes)


def draw_logo(original):
    """The English logo's tiles, from the tiles of the build so far (their red box and registered sign stay)."""
    body = letters()
    rim = {(x, y) for x, y in body if (x - 1, y) not in body or (x, y - 1) not in body}
    line = {(x + dx, y + dy) for x, y in body for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    old = logo_canvas(original)
    cells = logo_canvas(original, LOGO_ROWS)
    canvas = dict.fromkeys(cells, BLACK)
    outside = line - set(canvas)
    if outside:
        raise ValueError(f"title logo: {len(outside)} pixels outside its tiles, first {min(outside)}")
    for pixels, colour in ((line, ORANGE), (body, TEAL), (rim, WHITE)):
        canvas.update(dict.fromkeys(pixels, colour))
    x0, y0, x1, y1 = MARK
    mark = {(x, y): old[x, y] for x in range(x0, x1) for y in range(y0, y1)}
    if any(xy in line for xy, value in mark.items() if value != BLACK):
        raise ValueError("title logo: the letters touch the registered sign")
    canvas.update({xy: value for xy, value in mark.items() if value != BLACK})
    for (x, y), value in old.items():                   # the box itself; above it are the feet of the Japanese letters
        if y >= BOX_TOP:
            canvas[x, y] = value
    tiles = bytearray(original)
    for row, column, first, count in LOGO_ROWS + BOX_ROWS:
        for i in range(count):
            at = (first + i - LOGO_FIRST) * 16
            tiles[at:at + 16] = cut(canvas, (column + i) * 8, TOP + row * 8, BLACK)
    return bytes(tiles)


def draw_tree(dump, logo_tiles):
    """24 sprites (8x16): the tree wherever the logo is black."""
    source, canvas = unpack(dump, *TREE), {}
    for row, line in enumerate(TREE_ROWS):
        for i, index in enumerate(line):
            put(canvas, source[index * 16:][:16], TREE_X + i * 8, TOP + row * 8)
    logo = logo_canvas(logo_tiles)
    x0, y0, x1, y1 = MARK                               # no leaves around the small registered sign
    sprites = {(x, y): 0 if logo.get((x, y), BLACK) != BLACK or (x0 <= x < x1 and y0 <= y < y1) else 3 - value
               for (x, y), value in canvas.items()}
    return b"".join(cut(sprites, TREE_X + i * 8, TOP + pair * 16 + half, 0)
                    for pair in range(4) for i in range(6) for half in (0, 8))


def draw_strip(dump):
    """(tiles 01-1F, tiles 21-34) of the copyright strip: the artist's name, then the publisher's line as it was."""
    first, second = (unpack(dump, *record) for record in OLD_LINE)
    canvas = dict.fromkeys(((x, y) for x in range(STRIP_WIDTH) for y in range(24)), BLACK)
    for row in (0, 1):
        for i in range(11):
            put(canvas, first[(row * 11 + i) * 16:][:16], i * 8, 8 + row * 8)
        for i in range(9):
            put(canvas, second[(row * 9 + i) * 16:][:16], (11 + i) * 8, 8 + row * 8)
    for x in range(STRIP_WIDTH):                        # the feet of the Japanese name
        for y in range(8, 13):
            canvas[x, y] = BLACK
    x = art.CREDIT_X
    for char in art.CREDIT:
        if char == " ":
            x += 2
            continue
        rows = art.CREDIT_GLYPHS[char].split("|")
        for dy, row in enumerate(rows):
            for dx, dot in enumerate(row):
                if dot == "#":
                    canvas[x + dx, 8 - len(rows) + dy] = WHITE
        x += len(rows[0]) + 1
    if x - 1 > NAME_TILES * 8:
        raise ValueError(f"title credit: {x - 1} px, {NAME_TILES * 8} available")
    cells = [(i, 0) for i in range(NAME_TILES)] + [(i, row) for row in (1, 2) for i in range(LEFT)]
    right = [(i, row) for row in (1, 2) for i in range(LEFT, 20)]
    return tuple(b"".join(cut(canvas, i * 8, row * 8, BLACK) for i, row in part) for part in (cells, right))


def pictures(rom, dump):
    logo = draw_logo(unpack(rom, 0x41, 0x795C))
    left, right = draw_strip(dump)
    colours, palettes = draw_colours(dump)
    return {"logo": logo, "tree": draw_tree(dump, logo), "strip1": left[:7 * 16], "strip2": left[7 * 16:], "strip3": right,
            "colours": colours, "palettes": palettes}


def edits(rom, dump):
    """[(file offset, old bytes, new bytes)]. `rom` still has the title record of the 2 MiB base."""
    out, at, where = [(offset(BANK, 0x4000), b"\0", bytes((BANK,)))], START, {}
    for name, tiles in pictures(rom, dump).items():
        size = len(tiles).to_bytes(2, "little")
        record = tiles if name == "palettes" else b"\0" + size + b"\0\0" + size + b"\0\0" + tiles
        where[name] = at
        out.append((offset(BANK, at), bytes(len(record)), record))
        at += len(record)
    for site, (name, bank, address) in SITES.items():
        out.append((site, bytes((0x3E, bank, 0xCD, 0xD9, 0x06, 0x21)) + address.to_bytes(2, "little"),
                    bytes((0x3E, BANK, 0xCD, 0xD9, 0x06, 0x21)) + where[name].to_bytes(2, "little")))
    out += [(site, bytes.fromhex(old), bytes.fromhex(new)) for site, old, new in CODE]
    return out


def apply(rom, dump):
    changes = edits(rom, dump)
    for at, old, _new in changes:
        if rom[at:at + len(old)] != old:
            raise ValueError(f"title screen: unexpected bytes at {at:06X}")
    for at, _old, new in changes:
        rom[at:at + len(new)] = new
    return {"bank": f"{BANK:02X}", "bytes": sum(len(new) for _at, _old, new in changes)}


def self_test(dump):
    """The way the tree is cut must reproduce the game's own sprites from the game's own logo."""
    if draw_tree(dump, unpack(dump, 0x41, 0x795C)) != unpack(dump, 0x3C, 0x4CF2):
        raise ValueError("title screen: the tree sprites are not derived correctly")


def verify(built, dump):
    self_test(dump)
    changes = edits(built, dump)
    for at, _old, new in changes:
        if built[at:at + len(new)] != new:
            raise ValueError(f"title screen: wrong bytes at {at:06X}")
    return changes


def main():
    built, dump = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes(), title_art.ROM.read_bytes()
    verify(built, dump)
    print("build: carries the English title screen")
    if len(sys.argv) > 1:
        from PIL import Image
        image = Image.new("RGB", (160, 144))
        logo = logo_canvas(pictures(built, dump)["logo"])
        for (x, y), value in logo.items():
            outline, body = art.SHADES[(y - TOP) // 8 % 3] if y < 64 else ((24, 14, 0), (12, 0, 0))
            colour = ((31, 31, 31), outline, body, (0, 0, 0))[value]
            image.putpixel((x, y), tuple(part * 255 // 31 for part in colour))
        image.resize((640, 576), 0).save(sys.argv[1])


if __name__ == "__main__":
    main()
