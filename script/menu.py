"""menu.py: the translated menu screens.

Menu screens are not dialogue strings (see `docs/re/menu.md`): each screen is a glyph list plus a table of
`[count][tile]...` runs, where a tile number `0x40 + i` means "the i-th glyph in the list". Positions come from the
screen's own bytecode, so a translation must keep the same NUMBER of runs; a run may be lengthened or shortened.

Each entry:
    name        screen, for messages
    glyphs_at   file offset of the 0x00-terminated character-code list
    glyphs      the characters, in slot order - slot i renders as VRAM tile 0x40+i (32 slots maximum)
    runs_at     file offset of the run table
    runs        one entry per run, in draw order. A str is drawn as letters; a list of ints is written raw
    frame_at    file offset of the 6 x 21-byte frame records (`0x14` + 20 tiles)
    frame       optional {record index: 20 tile codes}, where a str letter is looked up in `glyphs` and an int is raw

The run table is padded with single-space runs to at least its original length, because `0x00` anywhere in the run
stream is fatal (it blanks the screen - see docs/re/menu.md).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Left box: text columns 2..6 (the cursor owns column 1, the divider is column 7), so five letters.
STATUS = {
    "name": "status menu (left tabs and bottom bar)",
    "glyphs_at": 0x11665,
    "glyphs": " ABCDEFGIKLMNOPQRSTUVXY",      # 22 slots: space + the letters the screen now uses
    "runs_at": 0x1160E,
    "runs": [
        "SKILL", "EQUIP", "ITEMS", "PARTY", "TACT", "STATS", "QUIT",
        "LV", "NEXT",
        [0xFB, 0xFC],          # HP/TP bar fragments, unchanged
        [0xFD, 0xFC],
    ],
    "frame_at": 0x11584,
    "frame": {
        # record 4 is the bottom bar: it spells フード / ガルド from glyph slots 0..4
        4: "0E F O O D 00 00 00 0E G A L D 00 00 00 00 00 00 0E",
    },
}

SCREENS = [STATUS]
