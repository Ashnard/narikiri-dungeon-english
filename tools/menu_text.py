"""menu_text.py: draw menu strings with the small dialogue font (D57).

Item names, skill names, descriptions and party names are all printed by one routine, bank 0 `0x123F`, which gives every
character its own 8x8 tile. This keeps the routine, its tile numbers and its padding, and only changes what goes into the
tiles: letters are drawn side by side, and the tiles left over at the end of a string stay blank. A string of n characters
fills n tiles as before, but never more than its field, so no screen layout moves and a list of eight tiles can show
names of thirteen letters (D58). tools/menu_names.py measures those names.

The message box of a battle is as wide as its text. The game counted letters; `measure` counts packed tiles instead. The
game also joined "name" and "what happened" in a buffer too short for full names, with small letters that text in RAM
cannot have, so the buffer is a longer one here, and the copy turns ROM text into capitals and puts a space between.

Rules the packed text follows:
- Two or more spaces are a column gap: the next character starts in its own original tile.
- A field of 12 or more cells wraps every `field` characters; a new row starts in its own original tile.
- Codes 0x60-0x7A are the apostrophe and a-z in ROM text, and kana in RAM text (names from Japanese saves), as in D56.
- Names in RAM are stored in capitals. A capital that follows another letter of the same name is drawn small.
"""
from vwf_rom_harness import KANA_CODES, KANA_INDEX, Asm, name_letter

BANK = 0xA0                 # code and its own copy of the font; 0x91-0x9F belong to the dialogue
CODE = 0x4010
LOOKUP, WIDTHS, FONT = 0x4400, 0x4500, 0x4600       # LOOKUP and WIDTHS must be page-aligned

# Bank 0 sites. The per-character call, and the 25-byte "pad with blanks" routine that runs at the end of every line.
CHAR_CALL = 0x1273
PAD = 0x1294
PAD_OLD = bytes.fromhex("FA 19 C7 4F FA 18 C7 91 D8 C8 47 C5 0E 00 CD C5 14 CD 8F 15 C1 05 20 F3 C9")
CHAR_OLD = bytes.fromhex("CD C5 14 CD 8F 15")       # draw it, move on one cell; the new call does both

# Scratch RAM that no code of the game refers to.
STATE = 0xC860
BASE, TILE, SUB, GAP, WIDTH, ROWS = (STATE + i for i in range(6))   # GAP: the last character was a space
CUR = STATE + 8             # 8 rows of the tile being filled
NEXT = CUR + 8              # 8 rows that spilled into the following tile
OUT = NEXT + 8              # 16 bytes: the finished tile in 2 bits per pixel
LAST_END = OUT + 16         # queue position after the last stored tile, and where its length is
LAST_LENGTH = LAST_END + 2
NAME_END = LAST_LENGTH + 2  # low byte of the source pointer after the last letter of a name in RAM, 0 = none
BOX_WIDTH = NAME_END + 1    # tiles of the battle message that `measure` saw last, plus HOLD
MESSAGE, MESSAGE_SIZE = BOX_WIDTH + 1, 40           # a battle message made of two parts, or the copy that is measured
STATE_END = MESSAGE + MESSAGE_SIZE

HOLD_BIT = 0x7F             # BIT 7,A
INSERTED = 0xC717           # not 0 while a control code prints a name from elsewhere
FIRST_TILE, FIELD, COUNT, SOURCE_HIGH =0xC700, 0xC718, 0xC719, 0xC708
COPY_INLINE, COPY_ROM, NEXT_CELL = 0x0A52, 0x0A28, 0x158F
SHEET = 0x2A * 0x4000 + 0x590B - 0x4000             # the game's font, 16 bytes per character code
BLANKS, BLANK_TILES = 0x583A, 20                    # 320 zero bytes in the same bank, the queue's current source bank

# The graphics queue runs from C200 to C4FF, and pages fill it before it is drawn. Drawing it early breaks pages that
# build their frame in the same pass. A stored tile takes 16 bytes plus a 5-byte header, where the original stored a
# 7-byte pointer, so the tiles of a string share one header and its blanks share one pointer.
QUEUE_POS = 0xC6BC
QUEUE_END = 0xC500
TAB = 0x7E                  # in ROM text: a single space that starts a new column
TO_COLUMN = 0x7D            # in ROM text: go on at tile SECOND_COLUMN of the row
SECOND_COLUMN = 6
HOLD = 0x80                 # added to a field of any width: stop at its last tile instead of wrapping

# Battle code in bank 46. Its message box takes the length of the text twice, to open and to close, and prints it.
BATTLE_STUBS = 0x11BF00     # free space at the end of the bank; the QOL addon uses 46:7B5A and up
SELECT_BANK, COPY, PRINT, LENGTH = 0x06D9, 0x06E4, 0x1236, 0x3F01
BOX_LENGTHS, BOX_PRINT = (0x1197BC, 0x119836), 0x119814
# The enemy panel printed names with no field. LD A,4 / ADD A,L / LD L,A / LD C,(HL) / LD A,L / SUB 4 / LD L,A / LD A,C ...
ENEMY_NAME = 0x119657
ENEMY_OLD = bytes.fromhex("3E 04 85 6F 4E 7D D6 04 6F 79 CD F7 04 E6 4F 47 CD D9 06 50 59 AF CD 36 12")
ENEMY_NEW = bytes.fromhex("3E 04 85 6F 7E CD F7 04 E6 4F 47 CD D9 06 50 59 3E 07 CD 36 12 00 00 00 00")
# The printer page centres a costume's name by the number of cells it took. CALL 06D9 / LD D,H / LD E,L / XOR A / CALL 1236
CENTRED, CENTRED_OLD = 0x35630, bytes.fromhex("CD D9 06 54 5D AF CD 36 12")
CENTRED_STUB = 0x37F00                              # free space at the end of bank 0D

# Battle messages made of a name and what happened to it, in bank 48.
OLD_MESSAGE = 0xD908                                # 20 bytes, then variables
MESSAGE_LOADS = (0x120020, 0x120027, 0x12004B, 0x1200BA, 0x1200F2, 0x12010D)        # LD DE/HL,D908
NAME_COPIES, EVENT_COPIES = (0x120023, 0x1200BD), (0x120044, 0x120106)              # CALL 06E4
MESSAGE_CODE = 0x123F00                             # free space at the end of the bank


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

    # --- one character, code in C: draw it and move on one cell, unless its field is full ---
    a.label("char")
    load(SOURCE_HIGH)
    a.emit(0x07)
    a.jr(0x38, "draw_it")
    a.emit(0x79, 0xFE, TO_COLUMN)
    a.jr(0x20, "draw_it")
    a.label("to_column")
    load(COUNT)
    a.emit(0xFE, SECOND_COLUMN)
    a.jr(0x30, "at_column")
    a.emit(0xCD, lo(NEXT_CELL), hi(NEXT_CELL))
    a.jr(0x18, "to_column")
    a.label("at_column")
    a.emit(0x06, SECOND_COLUMN)
    a.abs(0xC3, "skip_to")
    a.label("draw_it")
    a.abs(0xCD, "draw")
    load(FIELD)
    a.emit(0xB7)
    a.jr(0x20, "field")
    load(INSERTED)                                  # no field: every character takes a cell...
    a.emit(0xB7)
    a.jr(0x28, "move_on")
    load(TILE)                                      # ...but a name inside a message only takes the cells it fills
    a.emit(0xC6, 0x02, 0x47)
    load(COUNT)
    a.emit(0xB8, 0xD0)
    a.jr(0x18, "move_on")
    a.label("field")
    a.emit(0xCB, HOLD_BIT)
    a.jr(0x20, "holds")
    a.emit(0xFE, 12)
    a.jr(0x30, "move_on")                           # a wide field wraps
    a.label("holds")
    a.emit(0xE6, 0x7F, 0x47)
    load(COUNT)
    a.emit(0xB8, 0xD0)                              # RET NC: the field is full
    a.label("move_on")
    a.emit(0xC3, lo(NEXT_CELL), hi(NEXT_CELL))

    a.label("draw")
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
    a.emit(0xCB, HOLD_BIT)
    a.jr(0x20, "placed")
    a.emit(0xFE, 12)
    a.jr(0x38, "placed")
    a.emit(0x4F, 0x78)                           # C = field; A = B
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
    a.emit(0xE6, 0x7F, 0x91, 0xD8, 0xC8, 0x47, 0xC5)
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
    a.emit(0xFE, 2, 0xD4, 0, 0)                     # one column is only the space after the last letter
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

    # --- A = tiles that the packed text at bank A, address DE needs; all other registers stay ---
    a.label("measure")
    a.emit(0xC5, 0xD5, 0xE5)
    a.emit(0x62, 0x6B, 0xCB, 0x7C, 0x16, 0x01)      # HL = text; D = 1: in RAM
    a.jr(0x20, "start")
    a.emit(0xCD, lo(SELECT_BANK), hi(SELECT_BANK), 0x11, lo(MESSAGE), hi(MESSAGE), 0x01, MESSAGE_SIZE, 0x00,
           0xCD, lo(COPY), hi(COPY), 0x21, lo(MESSAGE), hi(MESSAGE), 0x16, 0x00)
    a.label("start")
    a.emit(0x01, 0x00, 0x00)                        # C = pixels; B = 1 after a letter of a name in RAM
    a.label("letter")
    a.emit(0x2A, 0xB7)
    a.jr(0x28, "measured")
    a.emit(0xD6, 0x20, 0x5F, 0x7A, 0xB7)
    a.jr(0x28, "advance")
    a.emit(0x7B, 0xD6, KANA_CODES[0] - 0x20, 0xFE, len(KANA_CODES))
    a.jr(0x30, "capital")
    a.emit(0xC6, KANA_INDEX, 0x5F, 0x06, 0x00)
    a.jr(0x18, "advance")
    a.label("capital")
    a.emit(0x7B, 0xD6, 0x21, 0xFE, 26, 0x78, 0x06, 0x00)    # the flags stay: is it A-Z? A = what came before
    a.jr(0x30, "advance")
    a.emit(0x04, 0xB7)
    a.jr(0x28, "advance")
    a.emit(0x7B, 0xC6, 0x20, 0x5F)                  # the small letter
    a.label("advance")
    a.emit(0xE5, 0x6B, 0x26, hi(LOOKUP), 0x7E, 0xFE, 0xFF)
    a.jr(0x28, "no_glyph")
    a.emit(0x6F, 0x26, hi(WIDTHS), 0x7E, 0x81, 0x4F)
    a.label("no_glyph")
    a.emit(0xE1)
    a.jr(0x18, "letter")
    a.label("measured")
    a.emit(0x79, 0xC6, 0x06, 0xCB, 0x3F, 0xCB, 0x3F, 0xCB, 0x3F, 0x47, 0xF6, HOLD)
    store(BOX_WIDTH)
    a.emit(0x78, 0xE1, 0xD1, 0xC1, 0xC9)
    code = a.resolve()
    return code, {name: CODE + at for name, at in a.labels.items()}


def message_routine():
    """Bank 48: copy one part of a battle message. The buffer is RAM, where a-z are kana, so ROM text becomes capitals."""
    a = Asm(MESSAGE_CODE % 0x4000 + 0x4000)
    a.label("event")
    a.emit(0x3E, 0x20, 0x12, 0x13)                  # a space first
    a.label("name")
    a.emit(0xCB, 0x7C, 0xC2, lo(COPY), hi(COPY))    # from RAM: the player's names, as they are
    a.emit(0xC5, 0xD5, 0xCD, lo(COPY), hi(COPY), 0xE1, 0xC1)
    a.label("letter")
    a.emit(0x7E, 0xD6, 0x61, 0xFE, 26)
    a.jr(0x30, "next")
    a.emit(0xC6, 0x41, 0x77)
    a.label("next")
    a.emit(0x23, 0x0D)
    a.jr(0x20, "letter")
    a.emit(0xC9)
    return a.resolve(), {name: MESSAGE_CODE % 0x4000 + 0x4000 + at for name, at in a.labels.items()}


# Menu rows whose columns are only one space apart.
COLUMNS = [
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
    if rom[CHAR_CALL:CHAR_CALL + 6] != CHAR_OLD or rom[PAD:PAD + len(PAD_OLD)] != PAD_OLD:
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
    rom[CHAR_CALL:CHAR_CALL + 6] = bytes((0xCD, lo(stub), hi(stub), 0, 0, 0))

    def patch(at, old, new):
        if rom[at:at + len(old)] != old or len(old) != len(new):
            raise ValueError(f"battle code at {at:06X} is not the original")
        rom[at:at + len(new)] = new

    def call(address, op=0xCD):
        return bytes((op, lo(address), hi(address)))

    # the battle message box, and the names in the enemy panel
    box_print = far("measure")
    stubs = box_print + bytes((0xFA, lo(BOX_WIDTH), hi(BOX_WIDTH))) + call(PRINT, 0xC3)
    patch(BATTLE_STUBS, bytes(len(stubs)), stubs)
    length = BATTLE_STUBS % 0x4000 + 0x4000
    for at in BOX_LENGTHS:
        patch(at, call(LENGTH), call(length))
    patch(BOX_PRINT, b"\xAF" + call(PRINT), call(length + len(box_print)) + b"\0")
    patch(ENEMY_NAME, ENEMY_OLD, ENEMY_NEW)
    centred = (b"\xF5\x54\x5D" + box_print[:-1] + b"\xF1" + call(SELECT_BANK)
               + bytes((0xFA, lo(BOX_WIDTH), hi(BOX_WIDTH))) + call(PRINT, 0xC3))
    patch(CENTRED_STUB, bytes(len(centred)), centred)
    patch(CENTRED, CENTRED_OLD, call(CENTRED_STUB % 0x4000 + 0x4000).ljust(len(CENTRED_OLD), b"\0"))
    message, parts = message_routine()
    patch(MESSAGE_CODE, bytes(len(message)), message)
    for at in MESSAGE_LOADS:
        patch(at + 1, OLD_MESSAGE.to_bytes(2, "little"), MESSAGE.to_bytes(2, "little"))
    for sites, part in ((NAME_COPIES, "name"), (EVENT_COPIES, "event")):
        for at in sites:
            patch(at, call(COPY), call(parts[part]))
    return {"bank": f"{BANK:02X}", "code_bytes": len(code)}
