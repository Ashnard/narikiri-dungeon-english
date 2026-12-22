"""menu_text.py: draw menu strings with the small dialogue font (D57).

Item names, skill names, descriptions and party names are all printed by one routine, bank 0 `0x123F`, which gives every
character its own 8x8 tile. This keeps the routine, its tile numbers and its padding, and only changes what goes into the
tiles: letters are drawn side by side, and the tiles left over at the end of a string stay blank. A string of n characters
still fills n tiles, so no screen layout moves.

Rules the packed text follows:
- Two or more spaces are a column gap: the next character starts in its own original tile.
- A field of 12 or more cells wraps every `field` characters; a new row starts in its own original tile.
- Codes 0x60-0x7A are the apostrophe and a-z in ROM text, and kana in RAM text (names from Japanese saves), as in D56.
- Names in RAM are stored in capitals. A capital that follows another letter of the same name is drawn small.
"""
from vwf_rom_harness import Asm, name_letter

BANK = 0xA0                 # code and its own copy of the font; 0x91-0x9F belong to the dialogue
CODE = 0x4010
LOOKUP, WIDTHS, FONT = 0x4400, 0x4500, 0x4600       # LOOKUP and WIDTHS must be page-aligned

# Bank 0 sites. The per-character call, and the 25-byte "pad with blanks" routine that runs at the end of every line.
CHAR_CALL = 0x1273
PAD = 0x1294
PAD_OLD = bytes.fromhex("FA 19 C7 4F FA 18 C7 91 D8 C8 47 C5 0E 00 CD C5 14 CD 8F 15 C1 05 20 F3 C9")
CHAR_OLD = bytes.fromhex("CD C5 14")

# Scratch RAM that no code of the game refers to.
STATE = 0xC860
BASE, TILE, SUB, GAP, WIDTH, ROWS = (STATE + i for i in range(6))   # GAP: the last character was a space
CUR = STATE + 8             # 8 rows of the tile being filled
NEXT = CUR + 8              # 8 rows that spilled into the following tile
OUT = NEXT + 8              # 16 bytes: the finished tile in 2 bits per pixel
LAST_END = OUT + 16         # queue position after the last stored tile, and where its length is
LAST_LENGTH = LAST_END + 2
NAME_END = LAST_LENGTH + 2  # low byte of the source pointer after the last letter of a name in RAM, 0 = none
STATE_END = NAME_END + 1

FIRST_TILE, FIELD, COUNT, SOURCE_HIGH = 0xC700, 0xC718, 0xC719, 0xC708
COPY_INLINE, COPY_ROM, NEXT_CELL = 0x0A52, 0x0A28, 0x158F
SHEET = 0x2A * 0x4000 + 0x590B - 0x4000             # the game's font, 16 bytes per character code
BLANKS, BLANK_TILES = 0x583A, 20                    # 320 zero bytes in the same bank, the queue's current source bank

# The graphics queue runs from C200 to C4FF, and pages fill it before it is drawn. Drawing it early breaks pages that
# build their frame in the same pass. A stored tile takes 16 bytes plus a 5-byte header, where the original stored a
# 7-byte pointer, so the tiles of a string share one header and its blanks share one pointer.
QUEUE_POS = 0xC6BC
QUEUE_END = 0xC500
TAB = 0x7E                  # in ROM text: a single space that starts a new column


def lo(value):
    return value & 0xFF


def hi(value):
    return value >> 8


def routine():
    a = Asm(CODE)

    def load(address):
        a.emit(0xFA, lo(address), hi(address))

    def store(address):
        a.emit(0xEA, lo(address), hi(address))

    # --- one character, code in C ---
    a.label("char")
    a.emit(0xC5)
    load(COUNT)
    a.emit(0xB7)
    a.jr(0x20, "not_first")
    load(FIRST_TILE)
    store(BASE)
    a.emit(0xAF)
    store(TILE)
    a.abs(0xCD, "clear")
    a.jr(0x18, "placed")
    a.label("not_first")
    a.emit(0x47)                                    # B = characters so far
    load(FIELD)
    a.emit(0xFE, 12)
    a.jr(0x38, "placed")
    a.emit(0x4F, 0x78)                              # C = field; A = B
    a.label("row")
    a.emit(0x91)
    a.jr(0x38, "placed")
    a.jr(0x20, "row")
    a.abs(0xCD, "skip_to")                          # B is a multiple of the field: a new row
    a.label("placed")
    a.emit(0xC1)
    load(SOURCE_HIGH)
    a.emit(0x07, 0x79)
    a.jr(0x38, "not_tab")
    a.emit(0xFE, TAB)
    a.jr(0x28, "column")
    a.label("not_tab")
    a.emit(0xFE, 0x20)
    a.jr(0x20, "ink")
    load(GAP)
    a.emit(0xB7)
    a.jr(0x28, "ink")
    a.label("column")
    load(COUNT)                                     # second space in a row: jump to the next original tile
    a.emit(0x3C, 0x47)
    a.abs(0xCD, "skip_to")
    a.emit(0x3E, 0x01)                              # a third space moves on by one more tile
    store(GAP)
    a.emit(0xC9)
    a.label("ink")
    a.emit(0x79, 0xFE, 0x20, 0x3E, 0x00)
    a.jr(0x20, "gap_known")
    a.emit(0x3C)
    a.label("gap_known")
    store(GAP)
    a.emit(0x79, 0xD6, 0x20, 0x5F)
    load(SOURCE_HIGH)
    a.emit(0xCB, 0x7F)
    a.jr(0x20, "in_ram")
    a.emit(0xAF)
    store(NAME_END)
    a.jr(0x18, "index")
    a.label("in_ram")
    name_letter(a, NAME_END, "index")
    a.label("index")
    a.emit(0x16, hi(LOOKUP), 0x1A, 0xFE, 0xFF, 0xC8)    # no glyph: nothing to draw
    a.emit(0x5F, 0x16, hi(WIDTHS), 0x1A)
    store(WIDTH)
    a.emit(0x6B, 0x26, 0x00, 0x29, 0x29, 0x29, 0x11, lo(FONT), hi(FONT), 0x19)      # HL = glyph rows
    a.emit(0x11, lo(CUR), hi(CUR), 0x3E, 0x08)
    a.label("blit")
    store(ROWS)
    load(SUB)
    a.emit(0x47, 0x2A, 0xE5, 0x67, 0x2E, 0x00, 0x04)    # B = SUB + 1; H = row, L = 0
    a.jr(0x18, "shift_test")
    a.label("shift")
    a.emit(0xCB, 0x3C, 0xCB, 0x1D)                  # SRL H; RR L
    a.label("shift_test")
    a.emit(0x05)
    a.jr(0x20, "shift")
    a.emit(0x1A, 0xB4, 0x12)                        # CUR[row] |= H
    a.emit(0x7B, 0xC6, 0x08, 0x5F, 0x1A, 0xB5, 0x12, 0x7B, 0xD6, 0x07, 0x5F)     # NEXT[row] |= L; next row
    a.emit(0xE1)
    load(ROWS)
    a.emit(0x3D)
    a.jr(0x20, "blit")
    a.emit(0x21, lo(WIDTH), hi(WIDTH))
    load(SUB)
    a.emit(0x86)
    store(SUB)
    a.emit(0xFE, 0x08, 0xD8)
    a.emit(0xD6, 0x08)
    store(SUB)
    a.abs(0xCD, "emit")
    a.emit(0x21, lo(NEXT), hi(NEXT), 0x11, lo(CUR), hi(CUR), 0x06, 0x08)
    a.label("carry")
    a.emit(0x7E, 0x12, 0xAF, 0x22, 0x13, 0x05)
    a.jr(0x20, "carry")
    a.emit(0xC9)

    # --- end of a line: finish the string's tiles, then pad the field as the original did ---
    a.label("end")
    load(COUNT)
    a.emit(0xB7)
    a.jr(0x28, "pad")
    a.emit(0x47)
    a.abs(0xCD, "skip_to")
    a.label("pad")
    load(COUNT)
    a.emit(0x4F)
    load(FIELD)
    a.emit(0x91, 0xD8, 0xC8, 0x47, 0xC5)
    load(FIRST_TILE)
    a.abs(0xCD, "blank")
    a.emit(0xC1)
    a.label("pad_cell")
    a.emit(0xC5, 0xCD, lo(NEXT_CELL), hi(NEXT_CELL), 0xC1, 0x05)
    a.jr(0x20, "pad_cell")
    a.emit(0xC9)

    # --- finish the current tile, blank every tile up to B, continue at tile B ---
    a.label("skip_to")
    a.emit(0xC5)
    load(SUB)
    a.emit(0xB7, 0xC4, 0, 0)
    a.fixups.append((len(a.code) - 2, "abs", "emit"))
    a.emit(0xC1)
    load(TILE)
    a.emit(0x4F, 0x78, 0x91)                        # A = B - TILE
    a.jr(0x38, "clear")
    a.jr(0x28, "clear")
    a.emit(0x57, 0x78)                              # D = tiles to blank
    store(TILE)
    a.emit(0x42)
    load(BASE)
    a.emit(0x81)
    a.abs(0xCD, "blank")
    a.label("clear")
    a.emit(0xAF)
    store(SUB)
    store(GAP)
    store(LAST_END + 1)                             # the next tile needs its own header
    store(NAME_END)
    a.emit(0x21, lo(CUR), hi(CUR), 0x06, 0x10)
    a.label("clear_row")
    a.emit(0x22, 0x05)
    a.jr(0x20, "clear_row")
    a.emit(0xC9)

    # --- queue CUR as tile BASE + TILE, then TILE += 1 ---
    a.label("emit")
    a.emit(0x21, lo(CUR), hi(CUR), 0x11, lo(OUT), hi(OUT), 0x06, 0x08)
    a.label("widen")
    a.emit(0x2A, 0x12, 0x13, 0x12, 0x13, 0x05)      # the font is one colour: both bitplanes are the same
    a.jr(0x20, "widen")
    a.emit(0x21, lo(TILE), hi(TILE))
    load(BASE)
    a.emit(0x86, 0x34, 0x4F, 0xE6, 0x7F)            # C = tile number; 00 and 80 do not follow the tile before them
    a.jr(0x28, "new_entry")
    a.emit(0x21, lo(QUEUE_POS), hi(QUEUE_POS), 0x5E, 0x23, 0x56)    # DE = queue position
    load(LAST_END)
    a.emit(0xBB)
    a.jr(0x20, "new_entry")
    load(LAST_END + 1)
    a.emit(0xBA)
    a.jr(0x20, "new_entry")
    a.emit(0x21, lo(LAST_LENGTH), hi(LAST_LENGTH), 0x2A, 0x66, 0x6F, 0x7E, 0xC6, 0x10, 0x22)    # length += 16
    a.jr(0x30, "extend")
    a.emit(0x34)
    a.label("extend")
    a.emit(0x21, lo(OUT), hi(OUT), 0x06, 0x10)
    a.label("extend_byte")
    a.emit(0x2A, 0x12, 0x13, 0x05)
    a.jr(0x20, "extend_byte")
    a.emit(0xAF, 0x12)                              # the queue's end mark
    a.emit(0x7B)
    store(QUEUE_POS)
    store(LAST_END)
    a.emit(0x7A)
    store(QUEUE_POS + 1)
    store(LAST_END + 1)
    a.emit(0xC9)
    a.label("new_entry")
    a.emit(0x79)
    a.abs(0xCD, "tile_address")
    a.emit(0x21, lo(OUT), hi(OUT), 0x01, 0x10, 0x00, 0xCD, lo(COPY_INLINE), hi(COPY_INLINE))
    a.emit(0x21, lo(QUEUE_POS), hi(QUEUE_POS), 0x5E, 0x23, 0x56, 0x7B)
    store(LAST_END)
    a.emit(0xD6, 20)
    store(LAST_LENGTH)
    a.emit(0x7A)
    store(LAST_END + 1)
    a.emit(0xDE, 0x00)
    store(LAST_LENGTH + 1)
    a.emit(0xC9)

    # --- queue B blank tiles from tile number A ---
    a.label("blank")
    a.emit(0xC5)
    a.abs(0xCD, "tile_address")
    a.emit(0xC1, 0x78, 0xCB, 0x37, 0x4F, 0xE6, 0x0F, 0x47, 0x79, 0xE6, 0xF0, 0x4F)      # BC = B * 16
    a.emit(0x21, lo(BLANKS), hi(BLANKS), 0xC3, lo(COPY_ROM), hi(COPY_ROM))

    a.label("tile_address")                         # DE = 0x8800 + ((A + 0x80) & 0xFF) * 16
    a.emit(0xC6, 0x80, 0xCB, 0x37, 0x57, 0xE6, 0xF0, 0x5F, 0x7A, 0xE6, 0x0F, 0xC6, 0x88, 0x57, 0xC9)
    code = a.resolve()
    return code, {name: CODE + at for name, at in a.labels.items()}


# Menu rows whose columns are only one space apart.
COLUMNS = [
    (0x13DF91, b"SKILL ITEM\x01", b"SKILL" + bytes((TAB,)) + b"ITEM\x01"),      # battle command menu
    (0x14262, b"Y N\0", bytes((0x59, TAB, 0x4E, 0))),   # screens place the tiles of this pair one by one
]

SHEET_CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ.,!?/():"

# Numbers fill one tile per digit, and the font's three-pixel digits look scattered there. These are five pixels wide and
# as tall as the font's capitals (rows 1-6 of the tile).
DIGITS = """
.###. ..#.. .###. .###. ...#. ##### .###. ##### .###. .###.
#...# .##.. #...# #...# ..##. #.... #.... ....# #...# #...#
#...# ..#.. ...#. ..##. .#.#. ####. ####. ...#. .###. #...#
#...# ..#.. ..#.. ....# #..#. ....# #...# ..#.. #...# .####
#...# ..#.. .#... #...# ##### #...# #...# ..#.. #...# ....#
.###. .###. ##### .###. ...#. .###. .###. ..#.. .###. .###.
""".split()


def digit(number):
    rows = [int(DIGITS[row * 10 + number].translate({46: "0", 35: "1"}), 2) << 3 for row in range(6)]
    return [0, *rows, 0]


def cell(rows, width, align="centre"):
    """One glyph in an 8-pixel cell of its own, as a 16-byte tile."""
    room = 8 - (width - 1)                          # the advance includes one column of space
    shift = {"left": 0, "centre": room // 2, "right": room}[align]
    return b"".join(bytes((row >> shift,)) * 2 for row in rows)


def shrink_sheet(rom, tables, encode):
    """Text drawn one letter per tile gets the small letters too, each centred in its tile."""
    lookup, widths, _widths_ascii, glyphs = tables
    for char in SHEET_CHARACTERS:
        code = encode[char]
        glyph = lookup[code - 0x20]
        align = "left" if char in ".," else "centre"
        at = SHEET + code * 16
        rom[at:at + 16] = cell(glyphs[glyph * 8:glyph * 8 + 8], widths[glyph], align)
    for number in range(10):
        at = SHEET + encode[str(number)] * 16
        rom[at:at + 16] = cell(digit(number), 6)


def apply(rom, tables):
    """Install the renderer. `tables` is vwf_rom_harness.font_tables()."""
    lookup, widths, _widths_ascii, glyphs = tables
    code, labels = routine()
    base = BANK * 0x4000
    if any(rom[base:base + 0x4000]):
        raise ValueError(f"menu text bank {BANK:02X} is occupied")
    if CODE + len(code) > LOOKUP or len(lookup) > 0x100 or len(widths) > 0x100 or FONT + len(glyphs) > 0x8000:
        raise ValueError("menu text renderer does not fit its bank")
    if rom[CHAR_CALL:CHAR_CALL + 3] != CHAR_OLD or rom[PAD:PAD + len(PAD_OLD)] != PAD_OLD:
        raise ValueError("the menu string printer is not the original one")
    blanks = 0x2A * 0x4000 + BLANKS - 0x4000
    if any(rom[blanks:blanks + BLANK_TILES * 16]):
        raise ValueError("the blank tiles in the font bank are in use")
    for at, old, new in COLUMNS:
        if rom[at:at + len(old)] != old:
            raise ValueError(f"menu columns at {at:06X} changed")
        rom[at:at + len(new)] = new
    if STATE_END > 0xC8B7:
        raise ValueError("menu text state runs into the game's own RAM")
    rom[base] = BANK                                # the far-call trampoline reads the bank id here
    for at, blob in ((CODE, code), (LOOKUP, lookup), (WIDTHS, widths), (FONT, glyphs)):
        rom[base + at - 0x4000:base + at - 0x4000 + len(blob)] = blob

    def far(label):
        return bytes((0xCD, 0xF7, 0x04, lo(labels[label]), hi(labels[label]), BANK, 0xC9))

    stub = PAD + 7
    rom[PAD:PAD + len(PAD_OLD)] = (far("end") + far("char")).ljust(len(PAD_OLD), b"\0")
    rom[CHAR_CALL:CHAR_CALL + 3] = bytes((0xCD, lo(stub), hi(stub)))
    return {"bank": f"{BANK:02X}", "code_bytes": len(code)}
