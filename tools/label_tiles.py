"""label_tiles.py: draw the fixed menu labels with the bold menu font (D57, D61).

Bank 0 `0x0959` uploads a page's glyph list, one tile per letter. This adds a step at its end: if the list belongs to a
page of script/menu_labels.py, ready-made pictures of whole labels replace the letters, and the page's rows point at
them. The number of cells in every row stays the same, so no layout moves and no code of the pages changes.

    python -X utf8 tools/label_tiles.py            # show how many tiles every page uses
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "script"), str(ROOT / "tools")]

import insert  # noqa: E402
import make_font_vwf  # noqa: E402
import menu_labels  # noqa: E402
from font_drawings import KERN  # noqa: E402
from vwf_rom_harness import Asm  # noqa: E402

BANK = 0xA1                 # code, index and block tables
PICTURE_BANKS = 0xA3, 0xA4  # a page's pictures are all in one of these; A2 is the title screen
CODE, INDEX, DATA = 0x4010, 0x4080, 0x4200
UPLOAD_END = 0x09B0         # the last 7 bytes of the uploader: LDH A,(80) / OR A / JP NZ,0DF9 / RET
UPLOAD_END_OLD = bytes.fromhex("F0 80 B7 C2 F9 0D C9")
QUEUE_BANK, COPY_ROM, RUN_QUEUE = 0x0934, 0x0A28, 0x0DF9
STATUS_LETTERS_SHA1 = "64e57eda4ca4b50fe1f42309e6ce7d23024f6c44"
CHUNK = 16                 # tiles per queue entry


def glyph_list(rom, at):
    """({tile: code}, address after the terminator) of a list in the uploader's format: base tile, codes, 01 n = skip."""
    tile, at = (rom[at] - 1) & 0xFF, at + 1
    tiles = {}
    while True:
        tile, code, at = (tile + 1) & 0xFF, rom[at], at + 1
        if code == 0:
            return tiles, at
        if code == 1:
            tile, at = (tile + rom[at] - 1) & 0xFF, at + 1
        else:
            tiles[tile] = code


class Font:
    def __init__(self, tables):
        self.lookup, self.widths, _ascii, self.glyphs = tables

    def glyph(self, char):
        index = self.lookup[insert.DIALOGUE[char] - 0x20]
        if index == 0xFF:
            raise ValueError(f"no small glyph for {char!r}")
        return self.glyphs[index * 8:index * 8 + 8], self.widths[index]

    def advances(self, text):
        return [self.glyph(char)[1] - (text[i:i + 2] in KERN) for i, char in enumerate(text)]

    def width(self, text):
        return sum(self.advances(text)) - 1                         # the last letter needs no gap after it

    def picture(self, text, cells, right=False):
        """The text as `cells` tiles of 16 bytes."""
        x = cells * 8 - self.width(text) if right else 0
        rows = [0] * 8
        for char, width in zip(text, self.advances(text)):
            bits, _advance = self.glyph(char)
            for y in range(8):
                rows[y] |= bits[y] << cells * 8 >> x + 8
            x += width
        return [b"".join(bytes(((row >> (cells - 1 - i) * 8) & 0xFF,)) * 2 for row in rows) for i in range(cells)]


def lay_out(rom, font, page):
    """({tile: 16 bytes}, {address: tile}, tiles available) for one page."""
    name = page["name"]
    tiles, _end = glyph_list(rom, page["list"])
    pool = sorted(page.get("only") or set(tiles) | set(page.get("extra", ())))
    for at, count in page.get("keep", ()):
        for tile in rom[at:at + count]:
            if tile in pool:
                pool.remove(tile)
    available = len(pool)
    pictures, writes, shared = {}, {}, {}

    def place(at, tile):
        if at in writes:
            raise ValueError(f"{name}: two labels at {at:06X}")
        writes[at] = tile

    labels = [(*label, None)[:4] for label in page["labels"]]
    for at, cells, text, option in labels:
        if option != menu_labels.PIN:
            continue
        for i, bits in enumerate(font.picture(text, cells)):
            tile = rom[at + i]
            if tile not in pool:
                raise ValueError(f"{name}: tile {tile:02X} of {text!r} is not free")
            pool.remove(tile)
            pictures[tile] = bits
            place(at + i, tile)
    blank = page.get("blank")
    if blank is None:
        blank = pool.pop()
        pictures[blank] = bytes(16)
    elif blank in pool:
        pool.remove(blank)
        pictures[blank] = bytes(16)
    for at, cells, text, option in labels:
        if option == menu_labels.PIN:
            continue
        if option == menu_labels.RUN:
            if not cells <= rom[at - 1] <= cells + 2:
                raise ValueError(f"{name}: {text!r} has {cells} cells, the run at {at - 1:06X} has {rom[at - 1]}")
            option = None
        right = text.startswith(">")
        text = text.lstrip(">")
        used = -(-font.width(text) // 8) if text else 0
        if used > cells:
            raise ValueError(f"{name}: {text!r} needs {used} cells and has {cells}")
        run = []
        for bits in font.picture(text, used, right) if used else ():
            if bits not in shared:                  # the same picture is stored once per page
                shared[bits] = pool.pop(0) if pool else None
                pictures[shared[bits]] = bits
            run.append(shared[bits])
        fill = [blank if option is None else option] * (cells - used)
        old = rom[at:at + cells]
        if option is None and any(0x04 <= tile <= 0x0F or tile in (0x14, 0x15) for tile in old):
            raise ValueError(f"{name}: {text!r} at {at:06X} covers the frame ({old.hex(' ')})")
        for i, tile in enumerate(fill + run if right else run + fill):
            place(at + i, tile)
    if None in pictures:
        raise ValueError(f"{name}: the labels need {len(pictures) + sum(t is None for t in shared.values()) - 1} tiles, "
                         f"the page has {available}")
    return pictures, writes, available


def routine():
    a = Asm(CODE)
    a.emit(0xE5, 0xF0, 0x80, 0xB7, 0xC4, RUN_QUEUE & 0xFF, RUN_QUEUE >> 8)    # what the uploader did here
    a.emit(0xD1, 0xD5, 0x21, INDEX & 0xFF, INDEX >> 8)                     # DE = end of the list just uploaded
    a.label("next")
    a.emit(0x2A, 0x4F, 0x2A, 0x47, 0xB1)                                   # BC = end of a known list, 0 = no more
    a.jr(0x28, "done")
    a.emit(0x79, 0xBB)
    a.jr(0x20, "other")
    a.emit(0x78, 0xBA)
    a.jr(0x28, "found")
    a.label("other")
    a.emit(0x23, 0x23)
    a.jr(0x18, "next")
    a.label("found")
    a.emit(0x2A, 0x66, 0x6F, 0x2A)                                         # the page's table: bank of the pictures, blocks
    a.emit(0xE5, 0xCD, QUEUE_BANK & 0xFF, QUEUE_BANK >> 8, 0xE1)
    a.label("block")                                                       # target 2, length 2, source 2; target 0 = end
    a.emit(0x2A, 0x5F, 0x2A, 0x57, 0xB3)
    a.jr(0x28, "draw")
    a.emit(0x2A, 0x4F, 0x2A, 0x47)                                         # BC = length
    a.emit(0xE5, 0x2A, 0x66, 0x6F, 0xCD, COPY_ROM & 0xFF, COPY_ROM >> 8)   # HL = source
    a.emit(0xE1, 0x23, 0x23)
    a.jr(0x18, "block")
    a.label("draw")
    a.emit(0x3E, 0x2A, 0xCD, QUEUE_BANK & 0xFF, QUEUE_BANK >> 8, 0xCD, RUN_QUEUE & 0xFF, RUN_QUEUE >> 8)
    a.label("done")
    a.emit(0xE1, 0xC9)
    return a.resolve()


def tile_address(tile):
    return 0x9000 + tile * 16 if tile < 0x80 else 0x8000 + tile * 16


def shared_letters(font):
    at, letters = menu_labels.SHARED_LETTERS
    return at, {tile: font.picture(char, 1, side == "right")[0] for tile, (char, side) in letters.items()}


def apply(rom, tables):
    """Rewrite the rows and install the pictures. `tables` is vwf_rom_harness.font_tables()."""
    font = Font(tables)
    base = BANK * 0x4000
    for number in (BANK, *PICTURE_BANKS):
        if any(rom[number * 0x4000:number * 0x4000 + 0x4000]):
            raise ValueError(f"label bank {number:02X} is occupied")
    if rom[UPLOAD_END:UPLOAD_END + 7] != UPLOAD_END_OLD:
        raise ValueError("the glyph list uploader is not the original one")
    bank = bytearray(0x4000)
    bank[0] = BANK
    code = routine()
    if CODE + len(code) > INDEX:
        raise ValueError("label routine does not fit")
    bank[CODE - 0x4000:CODE - 0x4000 + len(code)] = code

    sheets, rows, usage = [], {}, {}
    for page in menu_labels.PAGES:
        pictures, writes, available = lay_out(rom, font, page)
        clash = [at for at, tile in writes.items() if rows.get(at, tile) != tile]
        if clash:
            raise ValueError(f"{page['name']}: another page already owns the row at {clash[0]:06X}")
        rows.update(writes)
        sheets.append((page["list"], pictures))
        usage[page["name"]] = f"{len(pictures)}/{available}"
    sheets.append(shared_letters(font))
    status = b"".join(tile for _number, tile in sorted(sheets[-1][1].items()))
    if hashlib.sha1(rom[menu_labels.STATUS_LETTERS:][:48]).hexdigest() != STATUS_LETTERS_SHA1:
        raise ValueError("the status page's H, P and T tiles are not the original ones")
    rom[menu_labels.STATUS_LETTERS:menu_labels.STATUS_LETTERS + 48] = status

    index, data = INDEX, DATA
    seen = set()

    def put(blob):
        nonlocal data
        at = data
        if at + len(blob) > 0x8000:
            raise ValueError("the label tables do not fit their bank")
        bank[at - 0x4000:at - 0x4000 + len(blob)] = blob
        data += len(blob)
        return at

    stores = [bytearray((number,)).ljust(16, b"\0") for number in PICTURE_BANKS]

    def store(size):
        """The first picture bank with room for a whole page."""
        for number, blob in zip(PICTURE_BANKS, stores):
            if len(blob) + size <= 0x4000:
                return number, blob
        raise ValueError("label pictures do not fit their banks")

    for at, pictures in sheets:
        _tiles, end = glyph_list(rom, at)
        end = 0x4000 + end % 0x4000
        if end in seen:
            raise ValueError(f"two glyph lists end at {end:04X}")
        seen.add(end)
        blocks = []
        for tile in sorted(pictures):
            last = blocks[-1] if blocks else None
            if last and last[-1] + 1 == tile and tile != 0x80 and len(last) < CHUNK:
                last.append(tile)
            else:
                blocks.append([tile])
        number, blob = store(16 * len(pictures))
        table = bytes((number,))
        for block in blocks:
            source = 0x4000 + len(blob)
            blob += b"".join(pictures[tile] for tile in block)
            for value in (tile_address(block[0]), len(block) * 16, source):
                table += value.to_bytes(2, "little")
        record = end.to_bytes(2, "little") + put(table + b"\0\0").to_bytes(2, "little")
        bank[index - 0x4000:index - 0x4000 + 4] = record
        index += 4
    if index + 2 > DATA:
        raise ValueError("too many label pages")

    for at, tile in rows.items():
        rom[at] = tile
    rom[base:base + 0x4000] = bank
    for number, blob in zip(PICTURE_BANKS, stores):
        rom[number * 0x4000:number * 0x4000 + len(blob)] = blob
    rom[UPLOAD_END:UPLOAD_END + 7] = bytes((0xCD, 0xF7, 0x04, CODE & 0xFF, CODE >> 8, BANK, 0xC9))
    return {"bank": f"{BANK:02X}", "bytes": data - 0x4000 + sum(map(len, stores)), "tiles": usage}


def main():
    import vwf_rom_harness as harness
    rom = bytearray((ROOT / "build" / "topnd_en.gbc").read_bytes()).ljust(0x400000, b"\0")
    tables = harness.font_tables(make_font_vwf.MENU)
    for page in menu_labels.PAGES:
        try:
            pictures, _writes, available = lay_out(rom, Font(tables), page)
            print(f"{page['name']:28} {len(pictures)}/{available}")
        except ValueError as error:
            print(error)
    report = apply(rom, tables)
    print(f"bank {report['bank']}: {report['bytes']} bytes")


if __name__ == "__main__":
    main()
