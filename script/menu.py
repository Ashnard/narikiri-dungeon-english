"""menu.py: the translated menu screens.

Menu screens are not dialogue strings (see `docs/re/menu.md`). Each screen has three text-bearing tables in bank 4:

* a **glyph list** of character codes - slot *i* is uploaded to VRAM tile `0x40+i`;
* a table of **runs**, `[count][tile]...`, which hold the text as tile numbers;
* the **frame rows**, 21-byte records (`0x14` + 20 tiles) that draw the box and, for the status screen, the bottom bar.

Runs are drawn by a **display list** (`01 <dst16> <src16>` records, terminated by `0x00`) whose `src` fields are absolute
addresses of the runs. Growing a run therefore moves every later run, and the display list must be re-pointed at the new
addresses - that is what `tools/menu_patch.py` does from the data below. Positions do not move: the `dst` fields are
addresses in the 32-wide screen buffer at `WRAM 0xD243` and are left alone.

A few runs are drawn by code rather than by the display list (`LD HL,<run>` / far call); those addresses are listed in
`code_refs` and patched the same way.

Each screen entry:
    glyphs_at     file offset of the 0x00-terminated code list
    glyph_slots   the original slot count; the list is space-padded to it so its length never changes
    glyphs        the characters, slot order
    runs_at       file offset of the run table
    runs          one entry per run, in order: a str (letters) or a list of raw tile numbers
    display_list  file offset of the first `01 <dst> <src>` record
    list_runs     which run indices the display list points at, in record order
    code_refs     file offsets of 16-bit LE immediates (`LD HL,<run>`) for the remaining runs, in order
    code_runs     which run indices those immediates take
    frame_at      file offset of the 6 x 21-byte frame records
    frame         {record: 20 tiles}, a str with space-separated glyph letters / 2-digit hex tiles
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The left box: border column 0, cursor column 1, text columns 2..6, divider column 7. Five letters is the budget.
STATUS = {
    "name": "status menu",
    "glyphs_at": 0x11664,
    # The list the ROM ships is 36 codes long, but the uploader resets its VRAM window at 32 slots, so slots 32..35 of
    # the original overwrite slots 0..3 and are only ever used by the debug screen. 32 is the real budget.
    "glyph_slots": 32,
    "glyphs": " ACDEFGIKLMNOPQRSTUVXY",
    "runs_at": 0x1160E,
    "runs": [
        "SKILL", "EQUIP", "ITEMS", "PARTY", "TACT", "STATS", "PAUSE",
        "LV", "NEXT",
        [0xFB, 0xFC],          # HP / TP bar fragments, unchanged
        [0xFD, 0xFC],
    ],
    "display_list": 0x2809F,
    "list_runs": [0, 1, 2, 3, 4, 5, 6],
    "code_refs": [0x1052F, 0x10540, 0x10551, 0x10562],
    "code_runs": [7, 8, 9, 10],
    "frame_at": 0x11584,
    "frame": {
        # Record 4 is the bottom bar. Layout: border, FOOD, food-count field, divider, GALD, gald-count field, border.
        # The count fields are drawn right-aligned by code at (width, address) pairs; the two patches below narrow each
        # by one column so FOOD/GALD (4 letters) fit where フード/ガルド (3 glyphs) did.
        4: "0E F O O D 00 00 00 00 0E G A L D 00 00 00 00 00 0E",
    },
    # (offset, expected, new, why) - narrow the two counter fields by one column each
    "patches": [
        (0x103EF, 0x05, 0x04, "food count field width 5 -> 4"),
        (0x103F1, 0x47, 0x48, "food count field start 0xD447 -> 0xD448"),
        (0x10407, 0x06, 0x05, "gald count field width 6 -> 5"),
        (0x10409, 0x50, 0x51, "gald count field start 0xD450 -> 0xD451"),
    ],
}

SCREENS = [STATUS]

# Pages whose whole visible text is a single frame row with the glyph tiles baked in (a tab plus a submenu). There are
# no runs to rewrite: `glyphs_at` holds the page's list, and the row's tiles are replaced with slots from that list.
#
# Items page (B, down x2, A). Tab `どうぐ`, the `つかう` / `すてる` submenu, the category labels and the possession
# labels all draw from ONE list at 0x119D6 (`20 01 8A` -> base tile 0xAA, 44 glyphs). The row is `14 0E AA AB AC 0E
# 00*5 0E 00 AD AE AB 00 AF B0 B1 0E` at 0x1190F: tab (cols 1..3) then the submenu (cols 12..14 and 16..18).
#
# **THE LIST MUST NOT REACH TILE 0xE0.** Tiles 0xE0..0xEB are the party-name field: the pause panel prints the names
# there when the menu opens, and every later page (the party rows, the skill popup) COPIES those tiles instead of
# re-printing them. The first English list appended 26 letter slots, so it ran 0xAA..0xEF and one visit to ITEMS
# overwrote the names with its own letters - the beta13 playtest saw `BG` / `OFAC` on every page afterwards
# (work/beta13/ss1..ss4). Measured on the player's save: a freshly opened menu holds DIO / ML / KLUE at 0xE0..0xEB,
# and one visit to ITEMS replaces them with `BGOFACRYNH` (work/items3).
#
# So the letters live in slots nothing else reads: 0xAA..0xAD and 0xAF, measured free by parsing the costume
# encyclopedia's runs at 0x126AC..0x126FC (they use 0xAE and 0xB0..0xD5), plus the ten free tiles 0xD6..0xDF the game
# itself leaves between the list and the name field. Fifteen slots, so the wording needs 14 letters plus a space:
# tab ITM, submenu USE / DEL, categories SUIT / BDG / ACCESS / MED / GOODS / MEAL / ITM, empty line NONE, labels GOT.
# The kana at slots 6..43 stay verbatim because the encyclopedia page still draws them. The list is 54 slots, 0xAA..0xDF.
ITEMS = {
    "name": "items page (tab and submenu, relocated list)",
    "relocate": (0x13A4B, 0x2002B),      # (new file offset, offset of the LD HL immediate that points at the list)
    "raw_glyphs": bytes([
        0x20, 0x01, 0x8A,   # the 20 01 NN prefix sets the base tile; it must stay at the head of the list
        # slots 0..3: A B C D -> tiles 0xAA..0xAD (their kana are read by nothing else)
        0x41, 0x42, 0x43, 0x44,
        # slot 4: the original kana at tile 0xAE, which the costume encyclopedia page reads
        0xB6,
        # slot 5: E -> tile 0xAF, the one kana tile that nothing reads
        0x45,
        # slots 6..43: the original kana verbatim - the encyclopedia's runs still draw them
        0xC3, 0xD9, 0xBC, 0xAE, 0x0D, 0xC5, 0xC6, 0xD3, 0xB1, 0xD8, 0xCF, 0xBE, 0xDD, 0x7D, 0x80, 0x84,
        0x70, 0xB0, 0x94, 0xFB, 0x72, 0xED, 0x74, 0x7B, 0x81, 0x7E, 0x9B, 0xB8, 0x7F, 0x88, 0x78, 0x75,
        0x86, 0xC0, 0x1E, 0xC9, 0xAD, 0xCB,
        # slots 44..53: G I L M N O S T U space -> tiles 0xD6..0xDF, the free ten
        0x47, 0x49, 0x4C, 0x4D, 0x4E, 0x4F, 0x53, 0x54, 0x55, 0x20,
    ]),
    "base": 0xAA,
    "frame_at": 0x1190F,
    # tab (cols 1..3) and the use/del submenu (12..14, 16..18), addressing the slots above
    "frame": {0: "0E D7 DD D9 0E 00 00 00 00 00 0E 00 DE DC AF 00 AD AF D8 0E"},
    # The category list is a chain of count-prefixed runs; each count byte sits one before its first tile:
    #   0x11989 si-... 0x11992 ko-su-chi-yu-mu 0x11999 ba-tsu-ji 0x1199D a-ku-se-sa-ri-
    #   0x119A4 ku-su-ri 0x119A8 shi-na-ri-o-a-i-te-mu 0x119B1 ta-be-mo-no 0x119B6 do-u-gu
    "raw": [
        # the empty-line run draws its eight tiles from this list; it now spells NONE and pads with the space slot
        (0x11989, b"\x08\xb5\xb6\xb7\xb8\xb9\xba\xbb\xbc", "DA DB DA AF DF DF DF DF", "empty item list -> NONE "),
        (0x119BA, b"\x08\xb2\xd4\xab\xb2\xd4\xab\xd5\xbc", "AC DB D8 D8 AF AC DD DF", "collected -> COLLECT"),
        (0x11992, b"\x06\xbd\xbe\xbf\xc0\xc1\xc2", "DC DE D7 DD DF DF", "costume -> SUIT"),
        (0x11999, b"\x03\xc3\xc4\xc5", "AB AD D6", "badge -> BDG"),
        (0x1199D, b"\x06\xc6\xc7\xc8\xc9\xca\xc1", "AA AC AC AF DC DC", "accessory -> ACCESS"),
        (0x119A4, b"\x03\xcb\xaf\xb9", "D9 AF AD", "medicine -> MED"),
        (0x119A8, b"\x08\xcc\xcd\xca\xce\xc6\xcf\xd0\xc2", "D6 DB DB AD DC DF DF DF", "story items -> GOODS"),
        (0x119B1, b"\x04\xd1\xd2\xb7\xd3", "D9 AF AA D8", "food -> MEAL"),
        (0x119B6, b"\x03\xaa\xab\xac", "D7 DD D9", "items -> ITM"),
    ],
}
SCREENS.append(ITEMS)

# The panel behind the item rows' empty-list line. Its list at 0x12701 already carries S A R U W I N at
# slots 31..37 (the earlier label work), and the run 0x126B6 still draws `なにもありません`. O T H G and a
# space are appended at slots 38..42 (tiles 0xD8..0xDC, still below the name field at 0xE0), the list moves
# into bank 4's free gap, and the one uploader immediate is re-pointed. The run is 8 tiles, so NOTHING fits
# exactly.
EMPTY_LINE = {
    "name": "item/label panel empty line",
    "relocate": (0x13FC5, 0x2DA2A),
    "base": 0xB2,
    "raw_glyphs": bytes.fromhex(
        "20 01 92"
        "0D 1D DD B1 C3 C5 C6 D3 D8 CF BE BC AE DC C0 BD 7D 80 84 70 B0 94 A6 B8 11 BB C2 92 83 9D FD"
        "53 41 52 55 57 49 4E"
        "4F 54 48 47 20"
        "00"),
    "raw": [
        (0x126B6, bytes.fromhex("08 B7 B8 B9 B5 BA BB BC B4"),
         "D7 D8 D9 DA D6 D7 DB DC", "empty line -> NOTHING "),
    ],
}
SCREENS.append(EMPTY_LINE)

# Formation page. Its tab and its "formation leader" header are one frame row at 0x11A18, and both words come from a
# six-glyph list at 0x11A93: prefix `20 01 24`, then た れ つ リ ー ダ, base tile 0x44. The い of たいれつ is drawn from
# another upload (tile 0xF9), so the row is た[い]れつ. Six slots only fit six distinct letters, so the wording is
# TEAM (the page) and LEAD (the leader) - T,E,A,M,L,D is exactly six.
PARTY = {
    "name": "formation page (tab and leader header)",
    "glyphs_at": 0x11A96,
    "glyph_slots": 6,
    "base": 0x44,
    "glyphs": "TEAMLD",
    "runs_at": None,
    "frame_at": 0x11A18,
    "frame": {0: "0E T E A M 0E 00 00 0E 00 T E A M 00 L E A D 0E"},
}
SCREENS.append(PARTY)

# Skills page (B, A, A). Base tile 0xA2; list at 0x117AD begins と-く-ぎ-た-ん-ぜ-特-技-を-つ-か-う.
# The page's text lives in FIVE count-prefixed runs: the tab (a frame row at 0x1169E), "use a skill" (0x1174E),
# "nothing here" (0x11755) and the two help lines, which are runs of 17/16/15 tiles at 0x11765/0x11777/0x11788. All five
# index the SAME glyph list, so they must be translated together - translating three of five left the help lines as
# garbage (round 5) and the page was reverted.
SKILLS = {
    "name": "skills page (tab, prompt, empty line, help)",
    "glyphs_at": 0x117AD,
    "glyph_slots": 32,
    "base": 0xA2,
    # The shared generic UI list occupies tiles 0x9A..0xA7, so this list's slots 0..5 (tiles 0xA2..0xA7) are unsafe.
    # Slots 0..5 therefore hold six throwaway characters; the space glyph goes on slot 6 (tile 0xA8, the first safe
    # tile) and only the letters this page actually draws follow it. That is the whole point of the redesign: the old
    # list tried to carry the full alphabet plus a space (27 glyphs) in the 26 safe slots and could not, which is why
    # the page was disabled. This page needs 15 letters, so 22 slots is plenty.
    "glyphs": ".?!=:< SKLECTNOHIGUPAR",
    "runs_at": None,
    "frame_at": 0x1169E,
    # "SKL" tab; written as hex tiles because the raw/frame specs are resolved without the glyph table
    "frame": {0: "0E A9 AA AB 0E 00 00 00 00 0E 00 00 00 00 00 00 00 00 00 0E"},
    "raw": [
        (0x1174E, b"\x06\xa8\xa9\xaa\xab\xac\xad", "A9 AC AB AC AD AE", "SELECT prompt"),
        (0x11755, b"\x08\xae\xaf\xb0\xb1\xb2\xb3\xb4\xa6", "AF B0 AE B1 B2 AF B3 A8", "nothing-here line"),
        (0x11765, b"\x11\x00\x00\xb9\x00\xb9\x00\xaf\xa2\xad\xba\xa3\xbb\xbc\xa5\xa8\xa9\xf8",
         "AE B0 A8 B4 A9 AC A8 B6 A8 A9 AA B2 AB AB A8 A8 A8", "help line 1 TO USE A SKILL"),
        (0x11777, b"\x10\x00\xbd\xbe\xbf\xc0\xad\xaf\x00\xf0\xc1\xc2\xab\xac\xfa\xb3\xc3",
         "B5 B2 AD AA A8 B0 AF AC A8 AE B1 AC AF A8 A8 A8", "help line 2 PICK ONE THEN"),
        (0x11788, b"\x0f\x00\x00\x00\xaf\xa2\xad\xba\xa3\xbb\xbc\xa5\xa8\xa9\xac\xc4",
         "B5 B7 AC A9 A9 A8 B6 A8 AE B0 A8 B4 A9 AC A8", "help line 3 PRESS A TO USE"),
    ],
}
# The help rows also draw from the SHARED generic UI list at 0x12D87 (`+-○✕↑↓→←はいえHPT`), whose base tile is 0x9A, so
# it occupies tiles 0x9A..0xA7 - the skills list starts at 0xA2, so their first six slots collide and whichever uploads
# last wins. That is why letters on slots 0..5 (and the space glyph at slot 0) come out as は い え H P T or as symbols:
# enabling this without accounting for the overlap gives "T? ?S? A SKILL". The fix is to keep the skills list's slots
# 0..5 free and put the space + 26 letters on slots 6..31, but 26 letters + a space needs 27 slots and only 26 survive,
# so the wording has to drop the space (or one letter) - a wording decision, not a code one.
# The redesigned list above is superseded by SKILLS_PAGE (which relocates the list instead of fighting the overlap), so
# this screen stays off. Keeping both on made menu_patch refuse the same frame row twice (0x1169F).
# SCREENS.append(SKILLS)  # DISABLED: SKILLS_PAGE handles this page

# The はい / いいえ pair is NOT a run and NOT a dialogue string. It is baked into screen rows as tile numbers, and it
# kept escaping byte searches because the tile numbers belong to the SHARED generic UI list, which different screens
# upload at different bases: `A3 A3 A5` never occurs because the real tiles are `F9 F9 FA`.
#
# Measured on the save-file confirm screen (boot with the player's SRAM, START, A) by reading the BG map and matching
# each cell's VRAM tile against the font sheet at 0xA990B + code*16:
#
#   list 0x12D87 = prefix `E0 01 10` then `+ - ○ ✕ ↑ ↓ → ← は い え H P T`
#   BG row 6 read F8 F9 at cols 16,17 (はい) and row 8 read F9 F9 FA at cols 16..18 (いいえ)
#   tile 0xF0 held `+`, 0xF8 held font code 0xCA = は, 0xF9 い, 0xFA え, so base tile = 0xF0, slot i -> 0xF0+i
#
# The prefix is not glyphs: **base tile = prefix[0] + prefix[2]** (mod 256), and every list in the ROM obeys it -
# title `20 01 30` -> 0x50, items `20 01 8A` -> 0xAA, equipment `20 01 6D` -> 0x8D, skills `20 01 82` -> 0xA2,
# status detail `20 01 69` -> 0x89, formation `20 01 24` -> 0x44, this one `E0 01 10` -> 0xF0. Writing letters OVER a
# prefix byte (done once while probing) moves the whole list and garbles every tile it owns - so the prefix is data.
#
# Only THREE slots of that list are free to reuse. `H P T` (slots 11,12,13 -> tiles 0xFB..0xFD) are the HP / TP labels:
# `02 FB FC` (HP) and `02 FD FC` (TP) appear as runs on six screens (0x113F3, 0x11635, 0x11A8E, 0x11C72, 0x12171,
# 0x125B0). `+ - ○ ✕ ↑ ↓ → ←` are the menu/d-pad glyphs. So the only slots the pair itself owns are は い え (tiles
# 0xF8..0xFA), and the two widgets address them in different SHAPES:
#
#   narrow box  0x1138A  06 | 0e 00 F8 F9 00 0e |            yes = slots 8,9 at cells 2,3
#   narrow box  0x11395  06 | 0e 00 F9 F9 FA 0e |            no  = slots 9,9,10
#   wide box    0x1149F  14 | 0e ... 00 0e 00 F8 F9 00 0e    yes = slots 8,9 at cells 16,17
#   wide box    0x114C8  14 | 0e ... 0e 00 F9 F9 FA 0e       no  = slots 9,9,10
#   in-game box          a SEPARATE widget with its own codes - see "the in-game confirm pair" below.
#
# The negative answer is therefore `slot9 slot9 slot10` in every widget, i.e. it always doubles its middle letter. No
# English word does that, so with one blank slot the two answers become single letters, which is the only shape that
# reads correctly in all of them: Y and N. `YES` / `NO` needs five distinct letters and the list has three.
#
# This used to be blocked: the same three slots drew は/い/え in "you suspended the game", which was still Japanese, so
# turning the pair on corrupted it (`Nらんでください`, `きNてしま`). That message is a menu message now translated below
# (glyph list at 0x127F4 + 8 runs), it no longer references tiles F8..FA, and the pair is enabled with the message.
#
# `BYTES` is the in-place byte form for everything that is neither a glyph list nor a row:
# (offset, old_bytes, new_bytes, why). `menu_patch` validates `old` against the Japan dump and refuses a write whose
# target is not untouched, so a stale offset fails the build instead of shipping.
BYTES = [
    # The extractor skips the common katakana prefix before each error number.
    *((address + offset, bytes.fromhex("77 9a b0") + f"NO.0{number}".encode("ascii"),
       f"ERROR 0{number}".encode("ascii"), f"printer error {number}")
      for offset in (0, 0x16D)
      for number, address in enumerate((0xB7D7, 0xB7F9, 0xB81F, 0xB83D), 1)),
    # The renderer uploads 32 tiles. Map 18 on row one, 14 on row two,
    # and blank the remaining four cells rather than reading unrelated art.
    (0x10803, bytes.fromhex("06 02 0e 60 c5 e5 06 12 79 22 3c 05 20 fb e1 c1 11 40 00 19 79 c6 12 4f 05 20 e9 c9"),
     bytes.fromhex("06 12 3e 60 22 3c 05 20 fb 21 44 d4 06 0e 22 3c 05 20 fb af 22 22 22 22 c9 00 00 00"),
     "tactics help: map only uploaded tiles"),
    # The preview loads eight costume tiles at 82. The seven-cell name box
    # previously skipped the Japanese costume marker and lost the first letter.
    (0x30985, b"\x3e\x83", b"\x3e\x82", "tailor preview: first English tile"),
    (0x4EC3, bytes.fromhex("04 d9 a6 d0 d9 00"), b"TO \x04\xd9\0", "tailor: switch to boy"),
    (0x4EC9, bytes.fromhex("04 da a6 d0 d9 00"), b"TO \x04\xda\0", "tailor: switch to girl"),
    (0x12B71, bytes.fromhex("11 95 96 97 96 98 99 9a 92 9b 9c 9d f8 9e 9f a0 a1 a2"),
     bytes.fromhex("11 9d 93 9e 93 9f a0 a1 9f 97 9e 9b a1 94 9e 9e 9e 9e"),
     "tailor log: never ordered"),
    (0x12B83, bytes.fromhex("11 95 96 97 96 98 99 9a a3 a4 9c 9d f8 a5 a6 a0 a1 a2"),
     bytes.fromhex("11 95 9c 9d 9d 93 94 9e 93 9f a0 a1 9f 9e 9e 9e 9e 9e"),
     "tailor log: unavailable"),
    # The original ASCII Arcana labels bypass the Japanese string extractor.
    (0x26AB4, b" 9:THE HEMIT", b"9:THE HERMIT", "Arcana 9 inventory"),
    (0x26ADA, b" 12:THE HANGED MAN", b"12: HANGED MAN\0\0\0\0", "Arcana 12 inventory"),
    (0x26AF7, b" 14:TEMPERACE", b"14:TEMPERANCE", "Arcana 14 inventory"),
    (0x12443, bytes.fromhex("c0 c9 cf da 0b c4"), b"QUESTS", "Secret Memo heading"),
    # Bank 3 request records have only twelve bytes for year and town.
    (0xFC00, bytes(28), b"4408 VALHALLA\0" b"4203 VALHALLA\0", "shared memo locations"),
    # --- the "you suspended the game" message (see the block above it) ---
    # 0x127F4 is a 0x00-terminated GLYPH list - glyph i is uploaded to tile 0x20 + i - and the 8 runs below address those
    # tiles. Written as English it also stops being the main consumer of は/い/え from the shared list, which is what
    # allowed the はい/いいえ patch to be enabled.
    (0x127F4, bytes.fromhex("eab094a6a4c1adb311ddbccfc0a1bbb6bdd9c4b7a2ba"),
     bytes.fromhex("47414d45205355504e44a1544f5249434b594c465600"), "suspend message glyph list"),
    # 'GAME SUSPENDED.'
    (0x12770, bytes.fromhex("0f202122232425262728292a2b2a2c2d"),
     bytes.fromhex("0f20212223242526252723282923292a"), "suspend message run at 0x12770"),
    # 'TO RESUME PICK'
    (0x12780, bytes.fromhex("0f2ef92ff930313233f8342526272829"),
     bytes.fromhex("0f2b2c242d232526222324272e2f3024"), "suspend message run at 0x12780"),
    # 'CONTINUE'
    (0x12790, bytes.fromhex("0d2a2c3235362f37f83839313a23"),
     bytes.fromhex("0d2f2c282b2e2826232424242424"), "suspend message run at 0x12790"),
    # 'SUSPEND.'
    (0x1279E, bytes.fromhex("09fa37293b3c282ef92d"),
     bytes.fromhex("09252625272328292a24"), "suspend message run at 0x1279E"),
    # ONE USE ONLY.
    (0x127A8, bytes.fromhex("0e353d33363cf8242ef92ff9303132"),
     bytes.fromhex("0e2c282324262523242c2832312a24"), "suspend message run at 0x127A8"),
    # TO KEEP IT
    (0x127B7, bytes.fromhex("0b33fa3e2a2bf92b303d3b24"),
     bytes.fromhex("0b2b2c2430232327242e2b24"), "suspend message run at 0x127B7"),
    # SAVE AT A
    (0x127C3, bytes.fromhex("1033363c233d352a2cf93ff8243433403c"),
     bytes.fromhex("102521342324212b242124242424242424"), "suspend message run at 0x127C3"),
    # 'MEMORY STONE.'
    (0x127D4, bytes.fromhex("0e38293a3b4121422a3e3c282ef92d"),
     bytes.fromhex("0e2223222c2d3124252b2c28232a24"), "suspend message run at 0x127D4"),
    # --- the はい / いいえ pair ---
    (0x12D92, b"\xca", b"\x59", "generic UI slot 8 (tile 0xF8): は -> Y"),
    (0x12D93, b"\xb2", b"\x20", "generic UI slot 9 (tile 0xF9): い -> blank"),
    (0x12D94, b"\xb4", b"\x4e", "generic UI slot 10 (tile 0xFA): え -> N"),
    # the two いいえ rows: (F9 F9 FA) -> (FA 00 00) = N + two blanks; the はい rows already read Y
    (0x11398, b"\xf9", b"\xfa", "narrow いいえ row: first い -> N (0xFA)"),
    (0x11399, b"\xf9", b"\x00", "narrow いいえ row: second い -> blank"),
    (0x1139A, b"\xfa", b"\x00", "narrow いいえ row: え -> blank"),
    (0x114DA, b"\xf9", b"\xfa", "wide いいえ row: first い -> N (0xFA)"),
    (0x114DB, b"\xf9", b"\x00", "wide いいえ row: second い -> blank"),
    (0x114DC, b"\xfa", b"\x00", "wide いいえ row: え -> blank"),
    # --- the in-game confirm box's pair (the second widget, drawn by CODE, not from the shared list) ---
    # This one kept escaping every search because the handoff recorded "CA B2 B4 never occurs" - it does: five times,
    # and the one that matters is a 0x00-terminated 3-code string inside bank 5's CODE at 0x14262:
    #
    #   0x14242  LD (0xC700),A      ; A = the tile number of the first of the three glyphs (the caller chooses it)
    #   0x14245  ADD A,3 / LD (0xC747),A   ; 0xC747 = the first free tile after the pair, where the description starts
    #   0x1424A  LD HL,0xC745 / LD (HL),DE ; DE = the caller's back-reference
    #   0x14250  LD A,0 / LDH (0xD0),A / LD A,0x22 / LDH (0xD0),A
    #   0x14258  LD DE,0x4262      ; <- the 3-code string, CPU address in bank 5
    #   0x1425C  CALL 0x123F       ; the text interpreter prints exactly these three glyphs
    #   0x14262  CA B2 B4 00       ; は い え
    #
    # Two widgets call it through the far-call trampoline (`CALL 0x04F7` + addr + bank): file 0x2EFDE (bank 11, A=0xDD)
    # and file 0x34748 (bank 13, A=0xD8). So the pair lands in three DEDICATED tiles (0xD8/D9/DA or 0xDD/DE/DF), never in
    # the shared list's slots 8..10 - which is why the shared-list patch did not change this box. The widget then draws
    # five cells from those three glyphs: yes = [g0][g1], no = [g1][g1][g2] (measured on `work/states/prebox.state`:
    # map row 11 cells 17,18 and 24,25,26 hold tiles D8 D9 / D9 D9 DA). No English word survives that doubling, so the
    # three glyphs become Y / blank / N, i.e. `▶Y .... N`, and both labels read correctly in both cursor positions.
    #
    # Proved, not inferred: patching these three bytes in a scratch ROM turned VRAM tiles D8/D9/DA into A/B/C on the
    # frame the game starts (work/pair_stream_hook.py, work/pair_fix_test.py); writing Y/blank/N into D8..DA and opening
    # the box with `prebox.state` renders `▶Y .... N` (work/pair_fix_show.py, work/yn/yn_cur.png).
    (0x14262, b"\xca", b"\x59", "in-game confirm pair glyph 1 (は; the yes label's first cell): -> Y"),
    (0x14263, b"\xb2", b"\x20", "in-game confirm pair glyph 2 (い; yes cell 2 and both doubled no cells): -> blank"),
    (0x14264, b"\xb4", b"\x4e", "in-game confirm pair glyph 3 (え; the no label's third cell): -> N"),
    # --- form names (the status-detail page's left label on row 14) ---
    # The page prints the character's current form name by resolving a form id through a pointer table in bank 3 and
    # handing the resulting string to the interpreter at tile base 0x50, padded to the field's 8 cells (bank 12, CPU
    # 0x5686-0x5694: `LD A,(DE+0x15)` -> far call 0x40A9 -> `LD D,H / LD E,L / LD A,8 / CALL 0x1236`). The resolver at
    # file 0xC0A9 picks the table by id: ids 1..0x63 use the pointer table at 0xC18C, 0x64..0xC7 use 0xC3A0, and ids
    # above that use 0xC5B0. Because the tables are pointer tables, a longer English name only needs its pointer moved -
    # these three do that, into free bank-3 space at 0xFA58 (the only untouched zero run in bank 3).
    (0xFA58, bytes(9), b"NARIKIRI\x00", "form name A0 (なりきりし) relocated: NARIKIRI"),
    (0xC18C, b"\x12\x42", b"\x58\x7a", "form table A entry 0 pointer 0x4212 -> 0x7A58"),
    (0xFA62, bytes(9), b"NARIKIRI\x00", "form name B0 (なりきりし) relocated: NARIKIRI"),
    (0xC3A0, b"\x26\x44", b"\x62\x7a", "form table B entry 0 pointer 0x4426 -> 0x7A62"),
    (0xFA6C, bytes(6), b"ACTOR\x00", "form name A42 (やくしゃ): STAR -> ACTOR (the same fix the job table got)"),
    (0xC1E0, b"\x1d\x43", b"\x6c\x7a", "form table A entry 42 pointer 0x431d -> 0x7A6C"),
    # The form name fills its 8-cell field exactly (NARIKIRI is 8 letters, and 7 is the longest Japanese form name), so the
    # requirement label has to start one cell later to keep a gap: without this the screen reads `NARIKIRILIFE EXP 0`. The
    # value keeps its 2-cell field at cells 17..18 (and the box border is cell 19), which is why the label is the thing
    # that moved and why it is 7 glyphs ("LIFE XP"): an 8-cell label at cell 10 would end under the value.
    (0x31731, b"\x0c", b"\x0d", "status detail: LIFE EXP label dst 0xD40C -> 0xD40D (keeps a gap after the form name)"),
    # --- load screen bottom bar: ガルド -> GALD, じかん -> TIME ---
    # The two Japanese runs are 3 tiles each and the English is 4, so they move into the zero-filled gap at 0x13F20 (in
    # bank 4, right after the relocated save-file list) and the two `LD HL` immediates that draw them are re-pointed.
    # Tiles come from that screen's own relocated list: G=0x91 A=0x8D L=0x8B D=0x8E, T=0x90 I=0x93 M=0x92 E=0x94.
    (0x13F20, bytes(5), bytes.fromhex("04 91 8D 8B 8E"), "GALD run"),
    (0x13F25, bytes(5), bytes.fromhex("04 90 93 92 94"), "TIME run"),
    (0x35E55, b"\x45\x55", b"\x20\x7f", "GALD run re-pointed (0x5545 -> 0x7F20)"),
    (0x35E61, b"\x49\x55", b"\x25\x7f", "TIME run re-pointed (0x5549 -> 0x7F25)"),
    # --- in-game SAVE screen: データをセーブしますか? -> SAVE DATA?, ガルド -> GALD, じかん -> TIME ---
    # ENABLED and verified on screen: reached from the player's own save by walking to the memory stone in the twins'
    # house (`work/find_stone2.py` holds the route: up, up, right ... then A). Its run table is at 0x11DB1
    # (12 <prompt> / 02 47 48 LV / 03 49 4A 4B ガルド / 03 4C 45 4D じかん) and its glyph list at 0x11DC9 (base 0x3C,
    # 18 glyphs, uploaded by the only `LD HL,0x5DC9` + far-call-0x0959 site: `21 c9 5d` at 0x2D61A, operand 0x2D61B).
    # The list moves to 0x13F80 with eleven letter slots appended (tiles 0x4E..0x58), the prompt keeps its run in place
    # (12 tiles, padded with spaces so the LV run after it does not move), and GALD/TIME get new 4-tile runs at
    # 0x13FB0/0x13FB5 with the `LD HL` immediates re-pointed. The draw sites (all operand addresses, checked
    # byte-for-byte by `work/verify_handoff.py`) are 0x2D90C (prompt), 0x2D805/0x2D811/0x2D81D (LV x3), 0x2D829
    # (ガルド) and 0x2D835 (じかん).
    (0x11DB1, bytes.fromhex("0c3c3d3e3f403d414243444546"),
     bytes.fromhex("0c4e4f505154524f534f465454"), "SAVE DATA? prompt run"),
    (0x13FB0, bytes(5), bytes.fromhex("04 55 4f 56 52"), "save screen GALD run"),
    (0x13FB5, bytes(5), bytes.fromhex("04 53 57 58 51"), "save screen TIME run"),
    (0x2D829, b"\xc1\x5d", b"\xb0\x7f", "save screen GALD run re-pointed (0x5DC1 -> 0x7FB0)"),
    (0x2D835, b"\xc5\x5d", b"\xb5\x7f", "save screen TIME run re-pointed (0x5DC5 -> 0x7FB5)"),
    # --- the name-entry screen's labels (the kana keyboard itself is still Japanese; see the note in docs/status.md) ---
    # The screen's glyph list is at file 0x11F88 (`20 01 47` + 112 kana, base tile 0x67), uploaded by the `LD HL,0x5F88`
    # at file 0x230DB. Its labels are count-prefixed runs into that list: `05 00 7e 8a d6 79` draws ひらがな (the input-mode
    # label) and `04 6d 93 77 f9` draws けってい (confirm) - whose last tile 0xF9 is the SHARED list's い slot, which the
    # はい/いいえ patch blanks, so the label read `けって `.
    #
    # The list is replaced outright by a LATIN one, and it must serve BOTH keyboard pages - this is the MODE fix.
    #
    # The screen has two 50-key pages and they read the SAME glyph list from its two halves (base 0x67, 112 slots):
    #   page 1 (default)  draws the runs at 0x11F15, whose tiles are 0x9C..0xD5 -> slots 53..110 (the second half);
    #   page 2 (MODE)     draws the runs at 0x11EA7, whose tiles are 0x67..0x92 -> slots 0..43 (the first half), plus a
    #                     25-cell third column of small kana at tiles 0x93..0xA1 (slots 44..58).
    # The beta5 keyboard moved the list to base 0xB0 and repointed page 1's runs at it, which is why page 1 read letters
    # and page 2 drew stale tiles: one upload, and it no longer filled 0x67+. The fix keeps ONE upload and makes it fill
    # both halves again - the prefix goes back to base 0x67, page 1's runs stay where they are (so its layout, which is
    # verified, does not move), and the list is extended to 119 slots:
    #
    #   slots   0..43  (tiles 0x67..0x92)  page 2's letters, same position-by-position layout as page 1
    #   slots  44..72  (tiles 0x93..0xAF)  blanks - the MODE page's small-kana column has no meaning in English
    #   slots  73..118 (tiles 0xB0..0xDD)  page 1's letters, unchanged
    #
    # Base 0x42 was tried first and collided: something on this screen draws glyph data into tiles 0x42..0x46. 0x67 is
    # where the original list lived and 0xB0 is where the beta5 Latin list lived, so every tile written here was
    # written by one build or the other already; the shared UI list (0xF0+) and the header (0x30..0x41) stay clear.
    (0x13B40, bytes(123),
     bytes.fromhex("200147414345464748494a4b4c4d4e4f5051525354555657"
                   "5859303132333435363738392e213f2d3a2f282920202020"
                   "202020202020202020202020202020202020202020202020"
                   "202020204142434445464748494a4b4c4d4e4f5051525354"
                   "55565758595a30313233343536373839202ea1213f2d3a2f"
                   "282900"),
     "name-entry glyph list -> BOTH keyboard pages, base 0x67, 119 slots"),
    (0x230DC, b"\x88\x5f", b"\x40\x7b", "name-entry list upload re-pointed (0x5F88 -> 0x7B40)"),
    # Three page-2 keys drew their glyphs from the SHARED generic UI list instead of this one - the kana list omitted
    # い は え because those three already live there (tiles 0xF8..0xFA). That is fine in Japanese and fatal in English:
    # the はい/いいえ patch turned those tiles into Y / blank / N, so page 2 would have shown B as a blank and D and Z as
    # letters of the wrong word. Re-point the three cells at this list's own slots for the letters they need (page 1's
    # B, D and Z tiles, which render those glyphs anyway).
    (0x11EA7, b"\x05\x67\xf9\x68\xfa\x69", b"\x05\x67\xb1\x68\xb3\x69",
     "name-entry MODE page row 1: the い and え cells (shared list) -> B and D"),
    (0x11EC5, b"\x05\xf8\x7e\x7f\x80\x81", b"\x05\xc9\x7e\x7f\x80\x81",
     "name-entry MODE page row 1 right: the は cell (shared list) -> Z"),
    # One more MODE-page cell is a 0x00 placeholder that the engine never fills: the '.' key (page 1's tile 0xD6). Left
    # alone it is the only blank key on the page while its neighbour reads ',', so give it the space and period tiles.
    (0x11ED1, b"\x05\x87\x00\x88\x00\x89", b"\x05\x87\xd4\x88\xd6\x89",
     "name-entry MODE page row 3 right: the blank '.' cell -> space tile + period tile"),
    # The MODE page's own label is the word カタカナ, drawn from four tiles 9F A0 9F A1 - i.e. KA-TA-KA-NA, which
    # repeats a tile twice and so cannot spell MODE. It is the same widget as page 1's label (the cursor cell 0x00
    # followed by four glyphs), so point it at the same four tiles; page 1's tiles hold M O D E, and the A press on
    # this cell is what returns to page 1, so it must stay visible.
    (0x11EF3, b"\x05\x00\x9f\xa0\x9f\xa1", b"\x05\x00\xbc\xbe\xb3\xb4",
     "name-entry MODE page label: katakana -> MODE (page 1's label tiles)"),
    # the 13 keyboard runs, in the pointer table's order (0x11F67 -> 0x5F15, 6 bytes apart): three columns of five rows
    (0x11F15, b"\x05\xa2\xa3\xa4\xa5\xa6", b"\x05\xb0\xb1\xb2\xb3\xb4", "keyboard row 1: A B C D E"),
    (0x11F1B, b"\x05\x9f\xa7\xa8\xa9\xaa", b"\x05\xb5\xb6\xb7\xb8\xb9", "keyboard row 2: F G H I J"),
    (0x11F21, b"\x05\xab\xac\xad\xae\xaf", b"\x05\xba\xbb\xbc\xbd\xbe", "keyboard row 3: K L M N O"),
    (0x11F27, b"\x05\xa0\xb0\xb1\xb2\xb3", b"\x05\xbf\xc0\xc1\xc2\xc3", "keyboard row 4: P Q R S T"),
    (0x11F2D, b"\x05\xa1\xb4\xb5\xb6\xb7", b"\x05\xc4\xc5\xc6\xc7\xc8", "keyboard row 5: U V W X Y"),
    (0x11F33, b"\x05\xb8\xb9\xba\xbb\xbc", b"\x05\xc9\xca\xcb\xcc\xcd", "keyboard row 6: Z 0 1 2 3"),
    (0x11F39, b"\x05\xbd\xbe\xbf\xc0\xc1", b"\x05\xce\xcf\xd0\xd1\xd2", "keyboard row 7: 4 5 6 7 8"),
    (0x11F3F, b"\x05\xc2\x00\xc3\x00\xc4", b"\x05\xd3\xd4\xd5\xd6\xd7", "keyboard row 8: 9 space , . !"),
    (0x11F45, b"\x05\xc5\xc6\xc7\xc8\xc9", b"\x05\xd8\xd9\xda\xdb\xdc", "keyboard row 9: ? - : / ("),
    (0x11F4B, b"\x05\xca\xcb\xcc\x00\x92", b"\x05\xdd\xd4\xd4\xd4\xd4", "keyboard row 10: ) and blanks"),
    (0x11F51, b"\x05\xcd\x00\xce\xcf\xd0", b"\x05\xd4\xd4\xd4\xd4\xd4", "keyboard row 11: blanks"),
    (0x11F57, b"\x05\xd1\xd2\xd3\xd4\xd5", b"\x05\xd4\xd4\xd4\xd4\xd4", "keyboard row 12: blanks"),
    (0x11F5D, b"\x03\x9c\x9d\x9e", b"\x03\xd4\xd4\xd4", "keyboard row 13: blanks"),
    (0x11F61, b"\x05\x00\x7e\x8a\xd6\x79", b"\x05\x00\xbc\xbe\xb3\xb4", "input-mode label ひらがな -> MODE"),
    (0x11F83, b"\x04\x6d\x93\x77\xf9", b"\x04\xb3\xbe\xbd\xb4", "confirm label けってい -> DONE"),
]

# The name-entry keyboard's KEY CODES (see docs/re/name-entry.md). Turning the keys into Latin letters repointed the glyph
# list, but the byte each key *stores* comes from a separate kana list read by the handler at bank 8 0x2336E (it walks a
# pointer table at cpu 0x794C and appends the byte to the name buffer at 0xD6F1, which the field then draws as
# font(code)). So the Latin keyboard was cosmetic: typing BEE stored ナニヌ. Each row of five keys is five consecutive
# bytes and the whole list exists twice, 0x91 apart (the in-game kana/alphabet copies); both are patched, so a name comes
# out as ASCII whichever list the screen is reading.
#
# (offset, kana bytes the dump holds, ASCII bytes we want, label) - generated for the two copies below.
# The ten code rows are not one list: there are TWO groups of ten, one per keyboard page, and each group is ten
# 5-key rows in two blocks (block 0 = the left keyboard column, block 1 = the right one), stored twice 0x91 apart:
#
#     page 1 (default, katakana rows)  0x239B4..0x239C8  and  0x239CD..0x239E1
#     page 2 (MODE,    hiragana rows)  0x2396D..0x23981  and  0x23986..0x2399A
#
# The handler indexes a row by (column, row) - A = 5*E + D, with the block chosen by a pointer list at CPU 0x794C and
# selected by the group byte at 0xD721 (measured: 1 on page 1, 0 on page 2). So a key's stored code and the glyph it
# shows are two different tables, and only matching them row for row makes the keyboard honest. The beta5 table patched
# page 1's rows one row out of step and patched two of page 2's rows instead of page 1's, so several keys typed kana
# (the U V W X Y row typed タチツテト, the ) key typed ラリルレロ) while showing letters - found by pressing keys and
# watching the name buffer. The rows below are in the *display* order the runs use (runs 0..4 = the left column top to
# bottom, 5..9 = the right column), which is what matching every display glyph against the code rows confirms for BOTH
# pages in the Japan dump.
_NAME_KEY_ROWS = [
    # page 2 (MODE) - hiragana rows
    (0x2396D, "b1b2b3b4b5", "4142434445", "あいうえお -> A B C D E"),
    (0x23972, "b6b7b8b9ba", "464748494a", "かきくけこ -> F G H I J"),
    (0x23977, "bbbcbdbebf", "4b4c4d4e4f", "さしすせそ -> K L M N O"),
    (0x2397C, "c0c1c2c3c4", "5051525354", "たちつてと -> P Q R S T"),
    (0x23981, "c5c6c7c8c9", "5556575859", "なにぬねの -> U V W X Y"),
    (0x23986, "cacbcccdce", "5a30313233", "はひふへほ -> Z 0 1 2 3"),
    (0x2398B, "cfd0d1d2d3", "3435363738", "まみむめも -> 4 5 6 7 8"),
    (0x23990, "d420d520d6", "39202ea121", "や ゆ よ  -> 9 space , . !"),
    (0x23995, "d7d8d9dadb", "3f2d3a2f28", "らりるれろ -> ? - : / ("),
    (0x2399A, "dca6dd20b0", "2920202020", "わをん ー -> ) and blanks"),
    # page 1 (default) - katakana rows
    (0x239B4, "7475767778", "4142434445", "アイウエオ -> A B C D E"),
    (0x239B9, "797a7b7c7d", "464748494a", "カキクケコ -> F G H I J"),
    (0x239BE, "7e7f808182", "4b4c4d4e4f", "サシスセソ -> K L M N O"),
    (0x239C3, "8384858687", "5051525354", "タチツテト -> P Q R S T"),
    (0x239C8, "88898a8b8c", "5556575859", "ナニヌネノ -> U V W X Y"),
    (0x239CD, "8d8e8f9091", "5a30313233", "ハヒフヘホ -> Z 0 1 2 3"),
    (0x239D2, "9293949596", "3435363738", "マミムメモ -> 4 5 6 7 8"),
    (0x239D7, "9720982099", "39202ea121", "ヤ ユ ヨ  -> 9 space , . !"),
    (0x239DC, "9a9b9c9d9e", "3f2d3a2f28", "ラリルレロ -> ? - : / ("),
    (0x239E1, "9f69a020b0", "2920202020", "ワ ≡ ン ー -> ) and blanks"),
]
for _at, _kana, _ascii, _label in _NAME_KEY_ROWS:
    BYTES.append((_at, bytes.fromhex(_kana), bytes.fromhex(_ascii), "name-entry key codes: " + _label + " (copy 1)"))
    BYTES.append((_at + 0x91, bytes.fromhex(_kana), bytes.fromhex(_ascii), "name-entry key codes: " + _label + " (copy 2)"))

# The keyboard's third column (above MODE and DONE) is drawn blank, but its small-kana, kana-mark and comma keys still
# typed. All become space keys (D50, D55): four code rows, and the pair of tile numbers 0x42/0x43 the screen writes for
# the kana marks. The codes 01 and 02 that follow are MODE and DONE.
_BLANK_KEYS = [
    (0x2399F, "af20acadaea7a8a9aaaba5a42e"),    # page 2 (MODE)
    (0x239E6, "72206f70716a6b6c6d6ea5a42e"),    # page 1 (default)
]
for _at, _kana in _BLANK_KEYS:
    for _copy in (_at, _at + 0x91):
        BYTES.append((_copy, bytes.fromhex(_kana), b" " * 13, "name-entry hidden keys -> space"))
BYTES.append((0x23944, bytes.fromhex("3e 42 22 3c"), bytes.fromhex("3e 00 22 00"), "name-entry kana-mark tiles -> blank"))

# Small in-place text swaps: a page tab or similar label drawn from its own glyph list, where the box already has a
# fixed number of cells. `old` must match the Japan dump exactly and the English must have the same glyph count, so
# nothing moves - the same tiles simply render different characters.
#
# (offset, old_bytes, new_text, why)
LITERALS = [
    (0x11B4A, b"\xbb\xb8\xbe\xdd", "TACT", "tactics page tab (sa-ku-se-n, 4 cells)"),
    # Equipment page (B, down, A, A). Its list at 0x118CD is so-u-bi-zu-su-ba-tsu-ji-a-ku-se-sa-ri-... with base tile
    # 0x8D, so each word occupies its own run of slots and can be translated without touching the others. zu-su
    # (ha-zu-su) and the costume/stat words are left alone here - they belong to states of this page not yet walked.
    (0x118D0, b"\xbf\xb3\x1c", "EQP", "equipment tab and header (so-u-bi)"),
    (0x118D5, b"\xfb\x72\xed", "BDG", "badge label (ba-tsu-ji)"),
    (0x118D8, b"\x74\x7b\x81\x7e\x9b\xb0", "ACCESS", "accessory label (a-ku-se-sa-ri-)"),
    # Items page CATEGORY labels: NOT translated. An attempt assumed a-ku-se-sa-ri's slots were exclusive and was
    # wrong - the a (slot 28) is shared with shi-na-ri-o-a-i-te-mu, which then rendered with holes. The items list packs
    # its words tightly, so the tab and submenu rows must be repointed at dedicated slots before anything on this page
    # can be translated safely.
    # Items page (B, down, down, A). Its list at 0x119D6 is do-u-gu / tsu-ka-u / su-te-ru / ... with base tile 0xAA. The
    # three words SHARE one slot: do-u-gu is slots 0,1,2 and tsu-ka-u is slots 3,4,1, so the letter on slot 1 has to
    # suit both. With slot 1 = T the tab is ITM and the submenu is GET / DEL; the category words further down the list
    # are untouched, so the page stays consistent.
]

# Title screen start menu. Its list at 0x1155D (prefix `20 01 30`) starts sa-shi-yo-ka-ra-ji-me-ru..., base tile 0x50.
# Three rows are stored as bare tile arrays closed by a control byte, not count-prefixed runs: new game (10 tiles at
# 0x1143E), continue-from-suspension (16 at 0x11449) and continue-from-save (13 at 0x1145A). The i of sa-i-sho and the
# ha of ...-ha-jimeru are drawn from the shared generic list (tiles 0xF9/0xF8); the English does not need them.
TITLE = {
    "name": "title start menu",
    # The list's kana are NOT spare: with a save present the title also prints the save-slot lines from the same slots
    # (name, time), so replacing them with letters garbled those two lines - caught only when a save was finally tested.
    # Relocated copy keeps all 38 kana and appends letters for the menu rows, which are re-pointed at them.
    #
    # The letters start at slot 96 (tile 0xB0) because the SAVE-FILE SELECT screen reuses these same three rows AND
    # uploads its own list at base 0x82 with appended letters (0x8B..0x90): with the letters lower down the two screens
    # overwrote each other's tiles and the top box read `DIOま MLIまま` instead of the two options. Slots 38..95 are
    # fillers that keep this list's letters clear of every other screen's glyph ranges.
    "relocate": (0x13E00, 0x35A75),
    "base": 0x50,
    "raw_glyphs": bytes([
        0x20, 0x01, 0x30,
        0xBB, 0xBC, 0xAE, 0xB6, 0xD7, 0x0D, 0xD2, 0xD9, 0xC1, 0xAD, 0xB3, 0x11, 0xDD, 0xC0,
        0xC4, 0xBA, 0xDB, 0x81, 0xB0, 0xFD, 0x7D, 0x80, 0x84, 0x70, 0x94, 0xA6, 0xBD, 0x7A,
        0x6F, 0x9A, 0x7B, 0x83, 0xC2, 0x44, 0x45, 0x42, 0x55, 0x47,
        # slots 38..53: fillers (tiles 0x76..0x85)
        0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
        # slots 54..69: fillers (tiles 0x86..0x95)
        0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
        # slots 70..85: fillers (tiles 0x96..0xA5)
        0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
        # slots 86..95: fillers (tiles 0xA6..0xAF)
        0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
        # slots 96..114: N E W G A M C O T I U S P D V space H F R -> tiles 0xB0..0xC2
        0x4E, 0x45, 0x57, 0x47, 0x41, 0x4D, 0x43, 0x4F, 0x54, 0x49, 0x55, 0x53, 0x50, 0x44, 0x56, 0x20,
        0x48, 0x46, 0x52,
    ]),
    "raw": [
        # Two more title lines: 13-tile costume trade and the shortened print-character option (10 tiles), which fit
        # the save-present menu without ending halfway through a word. The Japanese lines are
        # ko-su-chi-yu-mu-wo-ko-u-ka-n-su-ru and
        # kya-ra-ku-ta--wo-i-n-ki-tsu-su-ru. They only appear once a save exists, which is why they went unnoticed.
        (0x11468, b"\x0d\x64\x65\x66\x67\x62\x68\x69\x5f\x5a\x53\x5c\x6a\x57",
         "B8 C2 B4 BD B1 BF B7 BA B8 C1 B9 B8 BB", "TRADE OUTFITS"),
        (0x11476, b"\x0d\x6b\x6c\x6d\x6e\x6f\x62\x69\xf9\x5c\x50\x70\x6a\x57",
         "BC C2 B9 B0 B8 BF B6 C0 B4 C2", "print character option"),
    ],
    "tiles": [
        (0x1143E,
         bytes([0x50, 0xF9, 0x51, 0x52, 0x53, 0x54, 0xF8, 0x55, 0x56, 0x57]),
         "B0 B1 B2 BF B3 B4 B5 B1 BF BF", "new game"),
        (0x11449,
         bytes([0x58, 0x59, 0x5A, 0x5B, 0x5C, 0x51, 0x5D, 0x5E, 0x5F, 0x60,
                0x53, 0x54, 0xF8, 0x55, 0x56, 0x57]),
         "B6 B7 B0 B8 B9 B0 BA B1 BF BB BA BB BC B1 B0 BD", "continue from suspension"),
        (0x1145A,
         bytes([0x61, 0x62, 0x63, 0x51, 0x5D, 0x5E, 0x5F, 0x60, 0x53, 0x54, 0xF8, 0x55, 0x56, 0x57]),
         "B6 B7 B0 B8 B9 B0 BA B1 BF BB B4 BE B1 BF", "continue from save"),
    ],
}
SCREENS.append(TITLE)

# Skills page (B, A, A). Base tile 0xA2, list at 0x117AA (prefix `20 01 82` + 38 glyphs). The tab, the "use a skill"
# prompt and the "nothing here" line all index that list, and the three help rows at 0x11765/0x11777/0x11788 index it
# too - which is why partial slot edits garbled them in rounds 5-7.
#
# Preserve the original slots and append English tiles C8..D9 for labels and help.
SKILLS_PAGE = {
    "name": "skills page (tab, prompt, empty line)",
    "relocate": (0x13B00, 0x3886C),
    "base": 0xA2,
    "raw_glyphs": bytes([
        0x20, 0x01, 0x82,                                  # prefix: sets the base tile, must stay at the head
        0xC4, 0xB8, 0x08, 0xC0, 0xDD, 0x0F, 0x5B, 0x5C, 0xA6, 0xC2, 0xB6, 0xB3, 0xC5, 0xC6, 0xD3,
        0xB1, 0xD8, 0xCF, 0xBE, 0x3C, 0x0D, 0xAE, 0x3E, 0xA5, 0xDB, 0xBB, 0xDA, 0xE0, 0xE5, 0xC1,
        0xAD, 0x41, 0x14, 0xBD, 0xD7, 0x15, 0x07, 0x1B,
        # slots 38..55: S K L E C T N O H I G space A B D P R U  ->  tiles 0xC8..0xD9
        0x53, 0x4B, 0x4C, 0x45, 0x43, 0x54, 0x4E, 0x4F, 0x48, 0x49, 0x47, 0x20,
        0x41, 0x42, 0x44, 0x50, 0x52, 0x55,
    ]),
    "frame_at": 0x1169E,
    "frame": {0: "0E C8 C9 CA 0E 00 00 00 00 0E 00 00 00 00 00 00 00 00 00 0E"},
    "raw": [
        (0x11744, bytes.fromhex("04 a5 a6 a5 f9"), "CF CE CB D3", "single target: ONE"),
        (0x11749, bytes.fromhex("04 a7 a6 a5 f9"), "D4 CA CA D3", "all targets: ALL"),
        (0x1175E, bytes.fromhex("06 b5 ac f9 b6 b7 b8"), "D9 CE C8 CB CD D3", "UNSET"),
        (0x1174E, b"\x06\xa8\xa9\xaa\xab\xac\xad", "C8 CB CA CB CC CD", "use-a-skill prompt"),
        (0x11755, b"\x08\xae\xaf\xb0\xb1\xb2\xb3\xb4\xa6", "CE CF CD D0 D1 CE D2 D3", "nothing-here line"),
        # The help rows carry engine-filled placeholders: the 0x00 bytes are overwritten with icons after the run is
        # copied, so they must be written back as 0x00. Row 14 keeps 0,1,3,5 and uses 13 cells; row 16 keeps 0 and 7
        # and uses 14. Writing letters over a placeholder makes them disappear under the icon - the round 6/7/18 bug.
        (0x11765, b"\x11\x00\x00\xb9\x00\xb9\x00\xaf\xa2\xad\xba\xa3\xbb\xbc\xa5\xa8\xa9\xf8",
         "00 00 B9 00 B9 00 D8 CB D2 D1 C8 CD CB D8 CB D6 D3", "help 1 (REGISTERED)"),
        (0x11777, b"\x10\x00\xbd\xbe\xbf\xc0\xad\xaf\x00\xf0\xc1\xc2\xab\xac\xfa\xb3\xc3",
         "00 D7 D8 CB C8 C8 D3 00 D4 D3 CD CF D3 D9 C8 CB", "help 2 (PRESS @ A TO USE)"),
        # Runs 3 and 4 are the ones the SKILL POPUP draws (the page draws 1 and 2). They were left in Japanese on
        # purpose - the note above says the popup copies its tiles rather than uploading this list - and that is exactly
        # the Japanese the player still sees, so they are translated here too, in the same relocated letter slots and
        # keeping their icon placeholders (0x00) at the head of the run.
        (0x11788, b"\x0f\x00\x00\x00\xaf\xa2\xad\xba\xa3\xbb\xbc\xa5\xa8\xa9\xac\xc4",
         "00 00 00 C8 CB CD D3 C8 C9 D1 CA CA C8 D3 D3", "help 3 popup (SET SKILLS)"),
        (0x11798, b"\x11\x00\xb6\xc5\xad\xc2\xab\xac\xad\xa8\xa9\xc6\xfa\xc4\xc7\xbc\xb3\xc3",
         "00 D4 D9 CD CF D3 D7 D1 CC C9 D3 C8 C9 D1 CA CA", "help 4 popup (AUTO PICK SKILL)"),
    ],
}
SCREENS.append(SKILLS_PAGE)

# Equipment page (B, down, A, A). List at 0x118CD (prefix `20 01 6D`, base tile 0x8D). The in-place LITERALS above
# already translate so-u-bi / ba-tsu-ji / a-ku-se-sa-ri-; this relocated copy carries those same edits AND appends
# letter slots: O, F at slots 41,42 (tiles 0xB6,0xB7) for the header's ha-zu-su -> OFF, N/space/U/I at 43..46
# (0xB8..0xBB) for NO EQUIP and NONE, and T, K at 47,48 (0xBC,0xBD) for the accessory-preview stat labels and GOT.
# Row 0x117E9 holds both the tab (cols 1..3) and the header (cols 12..14) plus the trailing 3 cells at 16..18 that
# read ha-zu-su.
EQUIP_PAGE = {
    "name": "equipment page (header remove label)",
    "relocate": (0x13C80, 0x227A3),
    "base": 0x8D,
    "raw_glyphs": bytes([
        0x20, 0x01, 0x6D,                                  # prefix
        0x45, 0x51, 0x50,                                  # slots 0..2  E Q P   (so-u-bi)
        0x0E, 0xBD,                                        # slots 3..4  unchanged (zu, su)
        0x42, 0x44, 0x47,                                  # slots 5..7  B D G   (ba-tsu-ji)
        0x41, 0x43, 0x43, 0x45, 0x53, 0x53,                # slots 8..13 A C C E S S
        0x7D, 0x80, 0x84, 0x70, 0x94, 0xBA, 0x0A, 0xB7, 0x1F, 0x08, 0xAE, 0xC1, 0xD8, 0xB8,
        0x1B, 0xD4, 0xBB, 0xBC, 0x0D, 0xC5, 0xC6, 0xD3, 0xB1, 0xCF, 0xBE, 0xDD, 0x14,
        0x4F, 0x46,                                        # slots 41..42 O F  -> tiles 0xB6,0xB7
        0x4E, 0x20, 0x55, 0x49,                            # slots 43..46 N space U I -> tiles 0xB8..0xBB
        0x54, 0x4B,                                        # slots 47..48 T K -> tiles 0xBC,0xBD
    ]),
    "frame_at": 0x117E9,
    "frame": {0: "0E 8D 8E 8F 0E 00 00 00 00 00 0E 00 8D 8E 8F 00 B6 B7 B7 0E"},
    "raw": [
        # EQPできません -> NO EQUIP (the run is 8 tiles; N/space/U/I are the four appended slots)
        (0x118C4, bytes.fromhex("08 8D 8E 8F B5 A2 B2 B3 B4"),
         "B8 B6 B9 8D 8E BA BB 8F", "equipment: EQPできません -> NO EQUIP"),
        # なにもありません -> NONE (same 8-tile run; N/O/N/E at appended slots, then spaces)
        (0x118BB, bytes.fromhex("08 AE AF B0 B1 A7 B2 B3 B4"),
         "B8 B6 B8 8D B9 B9 B9 B9", "equipment: なにもありません -> NONE"),
        # Accessory preview (B, down, A, A, down, A): the right pane's four stat labels. These used to draw kana
        # from this list, which also made them garble to `こQげき` once slots 0..13 became letters. Rewrite each
        # 4-tile run in place to its 3-letter abbreviation plus the list's space slot (0xB9), matching STATS_DETAIL.
        (0x118A2, bytes.fromhex("04 A0 8E A1 A2"), "95 BC BD B9", "equipment stat: kougeki -> ATK "),
        (0x118A7, bytes.fromhex("04 A3 8E A4 A5"), "93 8D B7 B9", "equipment stat: bougyo -> DEF "),
        (0x118AC, bytes.fromhex("04 A6 A7 A5 A8"), "BB B8 BC B9", "equipment stat: chiryoku -> INT "),
        (0x118B1, bytes.fromhex("04 91 A9 AA AB"), "95 94 BB B9", "equipment stat: subayasa -> AGI "),
        # Possession count label しょじ + the shared colon tile 0x1F -> GOT: (same wording as the item pages).
        (0x118B6, bytes.fromhex("04 AC A5 AD 1F"), "94 B6 BC 1F", "equipment: shouji -> GOT"),
    ],
}
SCREENS.append(EQUIP_PAGE)

# The save-file select screen (title -> CONTINUE SAVE -> A). Its only text of its own is the confirm prompt, drawn as a
# 20-cell row at 0x114A0 whose tiles are `82 62 6f 69 83 62 84 51 85 6a 53 86` = データをロードしますか? - the tiles for
# ー タ を し す か come from an earlier screen's upload, not from this screen's list at all, which is why the row cannot
# be read with the list alone. Its own list (0x1154D, prefix `76 01 0C` -> base 0x82, nine glyphs at 0x82..0x8A) is
# uploaded through the single `LD HL,0x554D` at 0x35D9D, so the list is relocated there with letter slots appended at
# 0x8B..0x90 and the prompt row repointed at them: `LOAD DATA?`.
# The はい/いいえ cells are left exactly as they are - they read Y / N through the shared list (see BYTES).
SAVEFILE = {
    "name": "save-file select screen (load prompt)",
    "relocate": (0x13F00, 0x35D9D),
    "base": 0x82,
    "raw_glyphs": bytes([
        0x76, 0x01, 0x0C,                                  # prefix: base = 0x76 + 0x0C = 0x82
        0xF4, 0x9E, 0xF5, 0xCF, 0x3F, 0x4C, 0x56, 0xE7, 0x9C,   # デ ロ ド ま ? L V ガ ル  (0x82..0x8A)
        # slots 9..14: L O A D space T -> tiles 0x8B..0x90
        0x4C, 0x4F, 0x41, 0x44, 0x20, 0x54,
        # slots 15..18: G M I E -> tiles 0x91..0x94, for the bottom bar's GALD / TIME
        0x47, 0x4D, 0x49, 0x45,
    ]),
    "tiles": [
        # border, L O A D _ D A T A ?, blanks, divider, cursor cell, Y, blank, blank, border
        (0x114A0,
         bytes([0x0E, 0x82, 0x62, 0x6F, 0x69, 0x83, 0x62, 0x84, 0x51, 0x85,
                0x6A, 0x53, 0x86, 0x00, 0x0E, 0x00, 0xF8, 0xF9, 0x00, 0x0E]),
         "0E 8B 8C 8D 8E 8F 8E 8D 90 8D 86 00 00 00 0E 00 F8 F9 00 0E", "load prompt row"),
    ],
    # The bottom bar's two labels are runs in the table at 0x11542: `02 87 88` (LV), `03 89 8A 84` (ガルド) and
    # `03 55 53 5C` (じかん), drawn by `LD HL` immediates at 0x35E31/0x35E3D/0x35E49 (LV) and 0x35E55/0x35E61. GALD and
    # TIME are one tile longer each, so the two runs move into the free space at 0x13F20 and their two immediates are
    # re-pointed - the writes live in BYTES (see "load screen bottom bar"). This is the LOAD screen only: the in-game save
    # screen keeps its own copies of these runs at 0x11DB1-0x11DC5 (`12 <prompt> 02 47 48 03 49 4A 4B 03 4C 45 4D`), so
    # translating these cannot affect it.
}
SCREENS.append(SAVEFILE)

# The in-game SAVE screen (reached at a memory stone) - ENABLED and verified on screen. Its whole text is one run table at
# 0x11DB1 drawn from its own glyph list at 0x11DC9 (prefix `20 01 1C` -> base 0x3C, 18 glyphs). This relocation plus the
# five BYTES entries above translate it (SAVE DATA? / GALD / TIME). Reached from the player's own save by walking to the
# memory stone in the twins' house and answering `SAVE HERE?` with Y (`work/find_stone2.py`).
SAVE_SCREEN = {
    "name": "in-game save screen (prompt + bottom bar)",
    "relocate": (0x13F80, 0x2D61B),   # operand of `LD HL,0x5DC9` at 0x2D61A
    "base": 0x3C,
    "raw_glyphs": bytes([
        0x20, 0x01, 0x1C,                                   # prefix: base = 0x20 + 0x1C = 0x3C
        0xF4, 0xB0, 0x83, 0xA6, 0x81, 0xFD, 0xBC, 0xCF, 0xBD,   # デ ー タ を セ ブ し ま す
        0xB6, 0x3F, 0x4C, 0x56, 0xE7, 0x9C, 0xF5, 0x0D, 0xDD,   # か ? L V ガ ル ド じ ん  (0x3C..0x4D)
        # slots 18..28: S A V E D T space G L I M -> tiles 0x4E..0x58
        0x53, 0x41, 0x56, 0x45, 0x44, 0x54, 0x20, 0x47, 0x4C, 0x49, 0x4D,
    ]),
}
SCREENS.append(SAVE_SCREEN)

# Status detail screen (B, down x5, A, A). List at 0x11CC6 (prefix `20 01 69`, 73 glyphs, base tile 0x89 - the つ of
# its つよさ tab is tile 0x89). Everything else on the screen is already English (DIO, LV, HP, TP, EXP); the Japanese is
# three labels. Relocated so 14 letter slots can be appended past the 73 kana (slots 73..86 -> tiles 0xD2..0xDF, chosen to
# stop short of the portrait tiles 0xE0..0xE3).
STATS_DETAIL = {
    "name": "status detail labels",
    "relocate": (0x13D00, 0x314AE),
    "base": 0x89,
    # The appended P/space/R/M glyphs used to land on tiles 0xDB..0xDE, which the pause menu uses for
    # its party-name/border tiles (MONA is 0xDB..0xDF). Opening stats overwrote them, so returning to
    # any menu showed the status letters as a broken border/name row. Move those four glyphs onto the
    # unused kana slots 0xA3..0xA6 and stop the list at 0xDA; menu_patch rewrites the list and every
    # run's tiles from these two keys, and check.py applies the same transform.
    "glyph_remap": {0xDB: 0xA3, 0xDC: 0xA4, 0xDD: 0xA5, 0xDE: 0xA6},
    "glyph_end": 0xDA,
    "raw_glyphs": bytes([
        # slots 0..2 were つ よ さ - the tab's three glyphs, and nothing else on this screen uses them once the labels
        # moved to the appended slots, so they can carry the tab's English directly (hypothesis under test).
        0x20, 0x01, 0x69, 0x53, 0x54, 0x41, 0xBD, 0xC5, 0xB5, 0xCB, 0xAE, 0xB3, 0xB7, 0xDD, 0xC8,
        0xAF, 0xB9, 0xF1, 0xB0, 0x7B, 0xD3, 0xD4, 0xD8, 0xC9, 0x0E, 0xC1, 0xAC, 0xD2, 0xDB, 0x0D,
        0xDC, 0xD9, 0xC0, 0xAD, 0xC4, 0x11, 0xBE, 0x3F, 0xD0, 0xB8, 0xB1, 0xC6, 0xBC, 0xD7, 0xCF,
        0x9D, 0xFE, 0x9C, 0x4C, 0x56, 0x45, 0x58, 0x43, 0x92, 0x80, 0x83, 0xB6, 0x1B, 0xBA, 0x0A,
        # slots 62..66 were ム バ ッ ジ ア - exactly the kana that spell コスチューム / バッジ / アクセサリ−, i.e. the three
        # headings this page translates, so nothing else references them once those runs are re-pointed. They now carry
        # K D G U B -> tiles 0xC7..0xCB, which the stat abbreviations need (ATK DEF LUCK AGI BDG) and which the appended
        # slots 0xCF..0xDE do not hold. Measured on every page of this screen family: 0xC7..0xCB is used by nothing else,
        # while 0xE0..0xEB is printed per character (name, outfit value) and 0x50..0x7F is the value printer's window.
        0x1F, 0x08, 0x7D, 0x84, 0x70, 0x4B, 0x44, 0x47, 0x55, 0x42, 0x81, 0x7E, 0x9B,
        # The list is 73 BYTES = 3 prefix + 70 glyphs, so slot 0 is つ (tile 0x89) and the first appended letter is
        # slot 70 -> tile 0xCF. (Measured: S landed at 0xCF, T at 0xD0.) Adding 73 instead was the round-30 garble.
        # slots 70..84: S T A N E X O V I C L F P space R -> tiles 0xCF..0xDD
        0x53, 0x54, 0x41, 0x4E, 0x45, 0x58, 0x4F, 0x56, 0x49, 0x43, 0x4C, 0x46, 0x50, 0x20, 0x52,
        # slot 85: M -> tile 0xDE, for the form-level label below ("FORM LV"). 0xDE was free on this screen: the list
        # ran to 0xDD and the portrait tiles start at 0xE0.
        0x4D,
    ]),
    "raw": [
        (0x11C7B, b"\x05\xae\xa8\xf9\xad\x89", "D2 D3 D4 D0 DC", "a-to-ik-tsu -> NEXT"),
        (0x11C34, b"\x06\xac\xa3\xa7\xad\x9a\x9d", "D2 D5 D6 D7 D8 D3", "mi-ju-ku-mo-no -> NOVICE"),
        (0x11C84, b"\x08\xa3\x93\xaa\xf9\x96\xf9\x96\x93", "D9 D7 DA D3 DC D4 DB", "ji-n-se-i-ke-i-ke-n -> LIFE XP (7 cells)"),
        (0x11C77, b"\x03\xb8\xb9\xfc", "D3 D4 DB", "EXP, as in the dump (its own three tiles are reused above)"),
        # Row 14's other requirement label: `ke-i-ta-i-re-be-ru` = けいたいレベル, drawn at row 14 col 11 when the form
        # needs a LEVEL instead of experience (bank 12 CPU 0x5698 checks the form record's first byte against 3).
        (0x11C66, b"\x07\x96\xf9\xa6\xf9\xb3\xb4\xb5", "DA D5 DD DE DC D9 D6", "ke-i-ta-i level -> FORM LV"),
        # The seven stat labels and the three costume/badge/accessory headings: ten contiguous count-prefixed runs ending
        # exactly at this page's glyph list (0x11C92+..+0x11CC6). Every English form below has the SAME tile count as the
        # Japanese it replaces, so the run table never shifts and no display-list or code immediate has to be re-pointed -
        # the whole fix is data. Tiles are slots of this page's own relocated list (see raw_glyphs); 0xDC is its space.
        #   chi-ka-ra        STR      ta-i-ka-ku    VIT      chi-ri-yo-ku  INT      su-ba-ya-sa   AGI
        #   ko-u-u-n         LUCK     ko-u-ge-ki    ATK      bo-u-gi-yo    DEF
        #   ko-su-chi-yu-mu  OUTFIT   ba-tsu-ji     BDG      a-ku-se-sa-ri-  ACCESS
        (0x11C92, b"\x03\x9f\xbe\xb1", "CF D0 DD", "stat: chikara -> STR"),
        (0x11C96, b"\x04\xa6\xf9\xbe\xad", "D6 D7 D0 DC", "stat: taikaku -> VIT"),
        (0x11C9B, b"\x04\x9f\x9c\x90\xad", "D7 D2 D0 DC", "stat: chiryoku -> INT"),
        (0x11CA0, b"\x04\x8c\xbf\x9b\x8b", "D1 C9 D7 DC", "stat: subayasa -> AGI"),
        (0x11CA5, b"\x04\xc0\x91\x91\x93", "D9 CA D8 C7", "stat: kouun -> LUCK"),
        (0x11CAA, b"\x04\xc0\x91\xc1\x92", "D1 D0 C7 DC", "stat: kougeki -> ATK"),
        (0x11CAF, b"\x04\xc2\x91\xc3\x90", "C8 D3 DA DC", "stat: bougyo -> DEF"),
        (0x11CB4, b"\x06\xc4\xbc\xc5\xc6\x98\xc7", "D5 CA D0 DA D7 D0", "heading: costume -> OUTFIT"),
        (0x11CBB, b"\x03\xc8\xc9\xca", "CB C8 C9", "heading: badge -> BDG"),
        (0x11CBF, b"\x06\xcb\x99\xcc\xcd\xce\x98", "D1 D8 D8 D3 CF CF", "heading: accessory -> ACCESS"),
        # The personality page's trait labels: 15 five-cell runs whose tiles are this list's kana (0x8C..0xAA) plus the
        # shared list's い at 0xF9. Each label is right-aligned in five cells, so a short word keeps its leading 0x00
        # placeholders. Counts are unchanged (5), so nothing moves; only the tiles change.
        #   sunao KIND   hyoukin COMIC   nekketsu EAGER   daaku DARK   omoiyari CARE   monozuki KEEN
        #   sunao KIND   ochame TEASE    iroke PULL      ijwaru MEAN    itawari GRACE   monozuki KEEN
        #   chuujitsu TRUE   tomodachi PALS   yasei FERAL
        (0x11BA4, b"\x05\x00\x00\x8c\x8d\x8e", "00 C7 D7 D2 C8", "trait sunao -> KIND"),
        (0x11BAA, b"\x05\x8f\x90\x91\x92\x93", "D8 D5 DE D7 D8", "trait hyoukin -> COMIC"),
        (0x11BB0, b"\x05\x00\x94\x95\x96\x89", "D3 D1 C9 D3 DD", "trait nekketsu -> EAGER"),
        (0x11BB6, b"\x05\x00\x00\x97\x98\x99", "00 C8 D1 DD C7", "trait daaku -> DARK"),
        (0x11BBC, b"\x05\x8e\x9a\xf9\x9b\x9c", "DC D8 D1 DD D3", "trait omoiyari -> CARE"),
        (0x11BC2, b"\x05\x00\x9a\x9d\x9e\x92", "00 C7 D3 D3 D2", "trait monozuki -> KEEN"),
        (0x11BD4, b"\x05\x00\x00\x8c\x8d\x8e", "00 C7 D7 D2 C8", "trait sunao -> KIND (second page)"),
        (0x11BDA, b"\x05\x00\x8e\x9f\xa0\xa1", "D0 D3 D1 CF D3", "trait ochame -> TEASE"),
        (0x11BE0, b"\x05\x00\x8e\xf9\xa2\x96", "00 DB CA D9 D9", "trait iroke -> PULL"),
        (0x11BE6, b"\x05\x00\xf9\xa3\xa4\xa5", "00 DE D3 D1 D2", "trait ijiwaru -> MEAN"),
        (0x11BEC, b"\x05\x00\xf9\xa6\xa4\x9c", "C9 DD D1 D8 D3", "trait itawari -> GRACE"),
        (0x11BF2, b"\x05\x00\x9a\x9d\x9e\x92", "00 C7 D3 D3 D2", "trait monozuki -> KEEN (second page)"),
        (0x11C04, b"\x05\x9f\xa7\x91\xa3\x89", "00 D0 DD CA D3", "trait chuujitsu -> TRUE"),
        (0x11C0A, b"\x05\x00\xa8\x9a\xa9\x9f", "00 DB D1 D9 CF", "trait tomodachi -> PALS"),
        (0x11C10, b"\x05\x00\x00\x9b\xaa\xf9", "DA D3 DD D1 D9", "trait yasei -> FERAL"),
    ],
    # The つよさ tab is NOT drawn from a row in this region: writing at 0x11AA7 and then 0x11AAD left the tab unchanged,
    # and those addresses are inside other structures, so both attempts are removed rather than left as blind writes.
    # Find the tab's own draw site before retrying.
}
# History: round 30 re-pointed the three labels at appended slots 73..86 and the screen rendered OIVE / OCLEPV / FAVTVIR,
# because the appended glyphs do not land at base+73 on this page (they land at base+70: S at tile 0xCF). Round 31 measured
# the real offset and the page has shipped since; the class-name/requirement fixes are in BYTES and the `raw` run below.
SCREENS.append(STATS_DETAIL)

# The narikiri change menu (the DRESSKIT item opens it): a costume list page and a detail page. Its glyph list at
# 0x12AD4 (prefix `20 01 83` -> base tile 0xA3, 56 glyphs) is uploaded through the single `LD HL,0x6AD4` at 0x21042 and
# is used ONLY by this screen family, so it is replaced outright with the English alphabet: slot i -> tile 0xA3+i,
# A-Z then a space at slot 26, filler spaces, and the dot glyph `・` kept at slot 55 because the list-row separators are
# the hardcoded tile 0xDA (code at 0x21D1B fills the row with 0xDA, not a run). Runs whose English fits the original
# tile count stay in place; the four that grow (MASTER, header, 特技, 特技のかず) move into bank 4's zero tail at 0x13C30 and
# the `LD HL,<run>` operands in bank 8 are re-pointed. The frame row at 0x12974 is the tab (きがえ) and the three
# header options; its spaces at columns 12 and 15 are the cursor cells, so the option layout keeps a blank before each.
CHANGE_MENU = {
    "name": "narikiri change menu (costume list and detail)",
    "relocate": (0x12AD4, 0x21043),   # operand of LD HL,0x6AD4 at 0x21042
    "base": 0xA3,
    "raw_glyphs": bytes([
        0x20, 0x01, 0x83,                                  # prefix: base = 0x20 + 0x83 = 0xA3
        0x41, 0x42, 0x43, 0x44, 0x45, 0x46, 0x47, 0x48,    # slots 0..7   A B C D E F G H
        0x49, 0x4A, 0x4B, 0x4C, 0x4D, 0x4E, 0x4F, 0x50,    # slots 8..15  I J K L M N O P
        0x51, 0x52, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58,    # slots 16..23 Q R S T U V W X
        0x59, 0x5A, 0x20,                                  # slots 24..26 Y Z space
        0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,    # slots 27..54: 28 filler spaces
        0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
        0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20,
        0x20, 0x20, 0x20, 0x20,
        0xA5,                                              # slot 55 -> tile 0xDA: keep the dot the list rows draw
    ]),
    "frame_at": 0x1295F,
    # row 1: tab CHG (cols 1..3), divider, cursor cell, ON RM SEE (cols 10..18; the blanks at 12 and 15 are the cursors)
    "frame": {1: "0E A5 AA A9 0E 00 00 00 0E 00 B1 B0 00 B4 AF 00 B5 A7 A7 0E"},
    "raw": [
        # stat labels: the same four-tile slots the STA page uses, rewritten in place (counts unchanged)
        (0x12A45, b"\x04\xab\xac\xad\xa3", "A3 B6 AD BD", "ATK"),
        (0x12A4A, b"\x04\xae\xac\xaf\xb0", "A6 A7 A8 BD", "DEF"),
        (0x12A4F, b"\x04\xb1\xb2\xb0\xb3", "AB B0 B6 BD", "INT"),
        (0x12A54, b"\x04\xb4\xb5\xb6\xb7", "A3 A9 AB BD", "AGI"),
        # "remaining CP" on the list rows and the CP label on the detail page
        (0x12A6B, b"\x02\xb8\xfc", "A5 B2", "CP label"),
        (0x12A6E, b"\x02\xb9\xba", "A5 B2", "remaining CP"),
        # きられません -> CANNOT
        (0x12A76, b"\x06\xa3\xbf\xc0\xc1\xc2\xaa", "A5 A3 B0 B0 B1 B6", "cannot wear"),
        # パラメーター -> PARAMS
        (0x12A88, b"\x06\xc6\xc7\xc8\xbe\xbd\xbe", "B2 A3 B4 A3 AF B5", "parameters"),
        # いちらんにもどる -> BACK
        (0x12A8F, b"\x08\xf9\xb1\xbf\xaa\xc9\xca\xcb\xa5", "A4 A3 A5 AD BD BD BD BD", "back to list"),
        # ひつようなもの -> NEEDED
        (0x12A98, b"\x07\xcc\xcd\xce\xac\xcf\xca\xd0", "B0 A7 A7 A6 A7 A6 BD", "needed"),
        # <ひつようなマスターコスチューム> -> NEED MSTR SUIT
        (0x12AB3, b"\x11\xd3\xcc\xcd\xce\xac\xcf\xbb\xbc\xbd\xbe\xd4\xbc\xd5\xd6\xbe\xd7\xd8",
         "B0 A7 A7 A6 BD AF B5 B6 B4 BD B5 B7 AB B6 BD BD BD", "required master costume"),
        # なにもありません -> NOTHING
        (0x12AC5, b"\x08\xcf\xc9\xca\xb9\xb2\xc1\xc2\xaa", "B0 B1 B6 AA AB B0 A9 BD", "nothing here"),
    ],
}
SCREENS.append(CHANGE_MENU)

# The four change-menu runs that need more tiles than their originals: (new file offset, old zero bytes, new run).
# Addresses are bank 4 CPU 0x7C30..0x7C4C, i.e. file 0x13C30..0x13C4C, in the equip-page list's zero tail.
BYTES += [
    # The item menu's bottom-bar count label しょじ (possession) - a 3-glyph run plus a small icon, drawn from the item
    # list's own tiles. It also appears on the costume encyclopedia's page (a second copy of the same run). Three
    # letters fit the label's 3 glyph cells: GOT, at the list's G/O/T slots (tiles 0xD6/0xDB/0xDD).
    (0x11984, bytes.fromhex("04 B2 B3 B4 1F"), bytes.fromhex("04 D6 DB DD 1F"), "items: possession label -> GOT"),
    (0x126AC, bytes.fromhex("04 B2 B3 B4 1F"), bytes.fromhex("04 D6 DB DD 1F"), "costume encyclopedia: possession label -> GOT"),
    # The girl's DEFAULT NAME. The name-entry screen opens with the name already filled from the string its pointer
    # names, and the JP string there is メル - two glyphs and a terminator, at bank 3 file 0xE60C. The English had to
    # be "ML" because the prompt "GIRL NAME? (MAX 4)" starts at the very next byte (0xE60F) and has its own pointer.
    # So "MEL" is written into bank 3's zero tail (file 0xFA78, CPU 0x7A78) and the name's pointer in the text table is
    # repointed to it; the prompt and its pointer are untouched. The table starts at file 0xC001 (the bank id is at
    # 0xC000) and lists CPU addresses: 0xC003 DIO, 0xC005 メル -> here, 0xC007 KLUE, with the prompts at 0xC02D/0xC02F/
    # 0xC031. Verified on screen: the field opens as `MEL` and the prompt still reads "GIRL NAME? (MAX 4)".
    (0xFA78, bytes(4), b"MEL\x00", "girl default name -> MEL (relocated into bank 3's zero tail)"),
    (0xC005, bytes.fromhex("0C 66"), bytes.fromhex("78 7A"), "girl default name pointer -> 0x7A78"),
    # --- the costume encyclopedia page (the change menu's SEE) ------------------------------------------------
    # The page has its OWN glyph list at file 0x11E27 (`20 01 8D` -> base tile 0xAD, 32 slots, tiles 0xAD..0xCC),
    # uploaded at 0x10A00 (`LD HL,0x5E27`), and draws its labels from count-prefixed runs whose addresses are code
    # immediates in bank 4:
    #   0x5DDF 0x11DDF  NO,            (tile 0xAD..  kept)
    #   0x5DE3 0x11DE3  CP             (tile 0xB0 + 0xFC, where 0xFC is 'P' from another list - kept)
    #   0x5DE6 0x11DE6  しょじ          -> GOT
    #   0x5DEA 0x11DEA  マスター        -> MSTR          (the master-costume name prefix)
    #   0x5DF0 0x11DF0  <ひつようなマスターコスチューム> -> <MASTER COSTUME>
    #   0x5E1B 0x11E1B  なし           -> NONE  (moved: 2 slots -> 4; see the repoint below)
    #   0x5E1E 0x11E1E  特技?ありません  -> NO SKILL
    #   0x5E02 0x11E02  ��んせ.け.けんが ひつよう  (untouched - still Japanese, see docs)
    #   0x5E12 0x11E12  ????????       (the '?' placeholder, kept)
    # Slots 0..3 must stay N O , C because the NO, and CP runs address those exact tiles. The 0x11E02 run
    # now spells <MASTER NEEDED>, so slot 6 (was じ) is D; the remaining kana slots stay because nothing
    # else reads them and they cost nothing.
    (0x11E27,
     bytes.fromhex("20 01 8D 4E 4F 2E 43 BC AE 0D 92 80 83 B0 3C CB C2 D6 B3 C5 7D 84 70 94 3E DD BE B9 07 3F 5B 5C B1 D8 CF 00"),
     bytes.fromhex(
        "20 01 8D"
        # 0:N 1:O 2:, 3:C 4:G 5:T 6:D 7:M 8:S 9:R 10:E 11:A 12:ひ 13:つ 14:よ 15:う
        "4E 4F 2E 43 47 54 44 4D 53 52 45 41 CB C2 D6 B3"
        # 16:U 17:K 18:I 19:L 20:< 21:> 22:ん 23:せ 24:け 25:が 26:? 27..31: space
        "55 4B 49 4C 3C 3E DD BE B9 07 3F 20 20 20 20 20"
        "00"),
     "costume encyclopedia list -> alphabet (30 of 32 slots)"),
    # The requirement line the page draws under the frame: 15 tiles, rewritten in place to <MASTER NEEDED>.
    # Tiles: < M A S T E R space N E E D E D >
    (0x11E02, bytes.fromhex("0F B3 C3 C4 F9 C5 F9 C5 C3 C6 00 00 B9 BA BB BC"),
     bytes.fromhex("0F C1 B4 B8 B5 B2 B7 B6 C8 AD B7 B7 B3 B7 B3 C2"),
     "encyclopedia: requirement run -> <MASTER NEEDED>"),
    (0x11DE6, bytes.fromhex("03 B1 B2 B3"), bytes.fromhex("03 B1 AE B2"), "encyclopedia: しょじ -> GOT"),
    (0x11DEA, bytes.fromhex("05 B4 B5 B6 B7 00"), bytes.fromhex("05 B4 B5 B2 B6 00"), "encyclopedia: マスター -> MSTR"),
    (0x11DF0, bytes.fromhex("11 B8 B9 BA BB BC BD B4 B5 B6 B7 BE B5 BF C0 B7 C1 C2"),
     bytes.fromhex("11 C1 B4 B8 B5 B2 B7 B6 C8 B0 AE B5 B2 BD B4 B7 C2 00"),
     "encyclopedia: <ひつようなマスターコスチューム> -> <MASTER COSTUME>"),
    (0x11E1E, bytes.fromhex("08 C8 C9 F8 CA CB CC C4 C3"), bytes.fromhex("08 AD AE C8 B5 BE BF C0 C0"),
     "encyclopedia: 特技?ありません -> NO SKILL"),
    # "なし" is only two cells and NONE needs four, so it moves to bank 4's tail and the draw site is repointed.
    (0x13FC0, bytes(5), bytes.fromhex("04 AD AE AD B7"), "encyclopedia: なし -> NONE (relocated)"),
    (0x10E9F, bytes.fromhex("21 1B 5E"), bytes.fromhex("21 C0 7F"), "encyclopedia: なし run pointer -> 0x7FC0"),
    (0x13C30, bytes(5), bytes.fromhex("04 AF B5 B6 B4"), "change menu: MASTER run (4 -> MSTR)"),
    (0x13C35, bytes(9), bytes.fromhex("08 B9 A7 A3 B4 BD A7 B5 A5"), "change menu: header きる やめる -> WEAR ESC"),
    (0x13C3E, bytes(7), bytes.fromhex("06 B5 AD AB AE AE B5"), "change menu: 特技 -> SKILLS"),
    (0x13C45, bytes(8), bytes.fromhex("07 B5 AD AB AE AE B5 BD"), "change menu: 特技のかず -> SKILLS"),
    # The old runs are dead once their code sites are re-pointed, but their slots now decode as letters when the list is
    # replaced, so blank them: a missed site then renders nothing instead of a garbage word.
    (0x12A71, b"\x04\xbb\xbc\xbd\xbe", b"\x04\xbd\xbd\xbd\xbd", "old MASTER run blanked"),
    (0x12A7D, b"\x07\xa3\xa5\x00\x00\xb6\xc3\xa5", b"\x07\xbd\xbd\xbd\xbd\xbd\xbd\xbd", "old header run blanked"),
    (0x12A85, b"\x02\xc4\xc5", b"\x02\xbd\xbd", "old 特技 run blanked"),
    (0x12ACE, b"\x05\xc4\xc5\xd0\xa9\xa8", b"\x05\xbd\xbd\xbd\xbd\xbd", "old 特技のかず run blanked"),
    # re-point the six LD HL,<run> operands in bank 8 at the relocated runs (0x7C30/37/40/47)
    (0x21A50, b"\x71\x6a", b"\x30\x7c", "change menu: MASTER draw site -> 0x7C30"),
    (0x21CD8, b"\x71\x6a", b"\x30\x7c", "change menu: MASTER draw site 2 -> 0x7C30"),
    (0x21B90, b"\x7d\x6a", b"\x35\x7c", "change menu: header draw site -> 0x7C35"),
    (0x21BAC, b"\x85\x6a", b"\x3e\x7c", "change menu: 特技 draw site -> 0x7C3E"),
    (0x2182B, b"\xce\x6a", b"\x45\x7c", "change menu: 特技のかず draw site -> 0x7C45"),
    *((site, (old - 0x8000).to_bytes(2, "little"), target.to_bytes(2, "little"),
       "Secret Memo year and town") for site, old, target in (
        (0xE984, 0xEBB4, 0x7C00), (0xE994, 0xEC2C, 0x7C00),
        (0xE9A4, 0xECA2, 0x7C00), (0xE9C4, 0xED8D, 0x7C0E),
        (0xE9D4, 0xEE09, 0x7C0E), (0xE9F4, 0xEEF6, 0x7C00),
        (0xEA04, 0xEF62, 0x7C00), (0xEA14, 0xEFE0, 0x7C00),
        (0xEA24, 0xF050, 0x7C00), (0xEA44, 0xF13D, 0x7C00),
        (0xEA54, 0xF1BB, 0x7C0E), (0xEB54, 0xF907, 0x7C00),
    )),
    # Bank 1 dungeon notices bypass the dialogue corpus. Keep the live item/name selectors.
    (0x4D45, bytes.fromhex("05 e8 fd ca 01 ba da b2 0d ae b3 20 d3 c3 cf be dd a1 00"),
     b"NO ROOM FOR\x01\x05\xe8\xfd!".ljust(19, b"\0"), "dungeon: item limit"),
    (0x4D58, bytes.fromhex("c5 b6 d0 ca 20 b6 d7 af 1a 14 bc c0 a1 00"),
     b"IT WAS EMPTY!\0", "dungeon: empty chest"),
    (0x4D66, bytes.fromhex("04 e8 fd ca a4 15 b8 a6 b3 b9 cf bc c0 a1 00"),
     b"\x04\xe8\xfd POISONED!".ljust(15, b"\0"), "dungeon: poison"),
    (0x4D75, bytes.fromhex("04 e8 fd ca a4 92 8e bc cf bc c0 a1 00"),
     b"\x04\xe8\xfd IS NUMB!\0", "dungeon: paralysis"),
    (0x4D82, bytes.fromhex("04 e8 fd ca a4 be b7 b6 bc cf bc c0 a1 00"),
     b"\x04\xe8\xfd PETRIFIED\0", "dungeon: petrification"),
    # --- the personality-change messages (bank 11 code loads these bank-1 templates) ---
    # The text engine prints 「<05E8FD>」 + a fixed suffix; the control inserts the new trait name. They are in bank 1
    # at 0x4DB4.., not in the dialogue extract, and are why beta8 still showed \u300cGENTLE\u300d\u306b\u306a\u3063\u305f.
    # The quote glyphs are \u300c\u300d (0xA2/0xA3) because the font has no ASCII double quote. The suffixes are kept
    # inside the original byte lengths so the neighbouring templates do not move.
    (0x4DB4, bytes.fromhex("a2 05 e8 fd a3 c6 d2 0c d2 c0 00"),
     bytes.fromhex("57 4f 4b 45 20 a2 05 e8 fd a3 00"), "personality awake: にめざめた -> WOKE"),
    (0x4DBF, bytes.fromhex("a2 05 e8 fd a3 c6 c5 af c0 00"),
     bytes.fromhex("49 53 20 a2 05 e8 fd a3 20 00"), "personality change: になった -> IS"),
    (0x4DC9, bytes.fromhex("a2 05 e8 fd a3 b6 d7 00"),
     bytes.fromhex("a2 05 e8 fd a3 20 20 00"), "personality change: から -> quoted name"),
    (0x4DD1, bytes.fromhex("a2 05 e8 fd a3 c6 c5 af c0 00"),
     bytes.fromhex("49 53 20 a2 05 e8 fd a3 20 00"), "personality change: になった -> IS (second copy)"),
    (0x4DDB, bytes.fromhex("b9 b2 c0 b2 07 20 bc dd b6 bc c0 00"),
     b"NEW FORM!".ljust(12, b"\0"), "battle: form evolved"),
    # --- the battle-result window title <アイテム> ---
    # The run 06 71..76 at bank 11 0x5DF7 draws six tiles from the glyph list at 0x5DFE (prefix 20 01 50, base 0x70):
    # slot 1 is <, 2..5 are アイテム, 6 is >. Only slots 2..5 change, so the run and the brackets stay put.
    (0x2D603, bytes.fromhex("74 75 86 94"), bytes.fromhex("49 54 45 4d"), "battle result title: アイテム -> ITEM"),
    # --- the small girl-face page: the copy at 0x06E4 writes 0x180 bytes from 0x7E30, whose first 0x40 bytes are
    # a two-byte-shifted copy of the face. The correct 16x16 face is at 0x7EF0 (same bank, 0x22). Intercept only the
    # exact (HL=0x7E30, DE=0x8240) copy: copy 0x7EF0 -> 0x8240 (0x40 bytes) for the face, then 0x7E70 -> 0x8280
    # (0x140) for the rest of the font page. All other copies go through the original routine unchanged.
    (0x06E4, bytes.fromhex("cd 0c 07"), bytes.fromhex("c3 40 3f"), "girl face: hook the 0x7E30 page copy"),
    (0x3F40, bytes(63),
     bytes.fromhex("7cfe7ec2763f7dfe30c2763f7afe82c2763f7bfe40c2763fcd0c0721f07e114082014000cd730621707e118082014001cd7306c31907cd0c07cd7306c31907"),
     "girl face: 0x7EF0 face + 0x7E70 font page split copy"),
]

# --- the four remaining UI runs (review queue 1) ---------------------------------------------------------
# Tailor material selection and preview share the alphabet at tile 8D.
_order_letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ ?"
BYTES.append((0x1260A, bytes.fromhex("c2d2a6beddc0b8bcc311bbc5c6d9b6d71415dad8cfbd3fd3b1ae0de7"),
              _order_letters.encode(), "tailor preview alphabet"))
for _at, _jp, _label in (
    (0x12507, "0e168d8e8f909192939495939697f9", "FIRST COSTUME"),
    (0x12516, "0e178d8e8f909192939495939697f9", "SECOND COSTUME"),
    (0x12529, "0f98998f8d939a9bfa9c919d939697f9", "WHAT TO MAKE?"),
    (0x12539, "04168d8e1f", "ONE:"),
    (0x1253e, "04178d8e1f", "TWO:"),
    (0x12543, "0a9e9f8f8d93a0a1a29ba3", "WHICH ONE?"),
    (0x1254e, "089899a4a5a0a19091", "NONE"),
    (0x12557, "0494a6a71f", "GOT:"),
    (0x1255c, "03a8a9aa", "GLD"),
    (0x12560, "038d939a", "YES"),
    (0x12564, "03ac8e9a", "NO"),
    (0x12568, "0e1ff2a2ad99ae9aafb0b19daea1a2", ":CAN WEAR NOW"),
    (0x12577, "0e1ff3a196ae9aafb0b19daea19091", ":NOT READY"),
    (0x12586, "0e1fb2b3b4b5b6b7b1a5f9a19091b8", ":WRONG SIZE"),
    (0x12595, "05b9bab49bbb", "ARTS"),
    (0x1259b, "04afbcbdae", "ATK"),
    (0x125a0, "04bebcbfa6", "DEF"),
    (0x125a5, "04c0a0a693", "INT"),
    (0x125aa, "04a2c1ac97", "AGI"),
    (0x125c1, "12b2c28dc3bc9800c4c5c6c7c8c5c9cac7cbb8", "MUST MASTER FIRST"),
    # The preview writes a two-digit value into cells 13 and 14.
    (0x125d4, "12a79190f9ccf9cc91b100a5b00000c28dc3bc", "STILL NEED     EXP"),
    (0x125e7, "0bb3b4b5b6b7b1a5f9a19091", "WRONG SIZE"),
    (0x125f3, "09cdceb4cf9091c3bcd0", "B ONLY"),
    (0x125fd, "09cdd1b4cf9091c3bcd0", "G ONLY"),
):
    _old = bytes.fromhex(_jp)
    _tiles = bytes(0x1F if c == ":" else 0x8D + _order_letters.index(c)
                   for c in _label.ljust(_old[0]))
    BYTES.append((_at, _old, _old[:1] + _tiles, "tailor: " + _label))
BYTES += [
    # 2) The Druaga floor banner list (0x12D72, base 0x30) moves to bank 4's free gap and gains
    #    N O T H I G space at slots 17..23. NOTHING (8) fits the 0x12D69 run; FLOOR needs a five-tile
    #    run, so it moves to 0x13D80 and the 0x12D65 immediate is re-pointed.
    (0x13D80, bytes(6), bytes.fromhex("05 48 49 42 42 4A"), "Druaga floor run -> FLOOR"),
    (0x36B09, bytes.fromhex("65 6D"), bytes.fromhex("80 7D"), "Druaga floor run pointer -> 0x7D80"),
]

# --- the battle item window's stale header row (window map 0x9C40) ---
# The item page is copied as one block from the WRAM page buffer C35B to the window map at 9C40
# (call site 483E, copy routine 0673). The first five source tiles are the stale `LTPHE` header; the
# row above is filled with the blank tile 03 by the setup at 482A, so skipping the first five bytes of
# THIS copy leaves the row blank and shifts the rest of the page by five, unchanged. The condition
# checks source C35B and destination 9C40, so no other page copy is touched.
BYTES += [
    (0x483E, bytes.fromhex("CD 73 06"), bytes.fromhex("CD A3 20"),
     "battle item: page copy -> skip the LTPHE row"),
    (0x20A3, bytes(42),
     bytes.fromhex("7C FE C3 20 22 7D FE 5B 20 1D 7A FE 9C 20 18 7B FE 40 20 13 "
                   "7D C6 05 6F 7B C6 05 5F 79 D6 05 4F 78 DE 00 47 C3 73 06 C3 73 06"),
     "battle item: blank row 9C40 by skipping 5 bytes of the page copy (0673)"),
    (0x4843, bytes.fromhex("CD 16 0E"), bytes.fromhex("CD D0 20"),
     "battle item: page copy (0E16 path) -> skip the LTPHE row"),
    (0x20D0, bytes(42),
     bytes.fromhex("7C FE C3 20 22 7D FE 5B 20 1D 7A FE 9C 20 18 7B FE 40 20 13 "
                   "7D C6 05 6F 7B C6 05 5F 79 D6 05 4F 78 DE 00 47 C3 16 0E C3 16 0E"),
     "battle item: blank row 9C40 by skipping 5 bytes of the page copy (0E16)"),
]

# --- the encyclopedia's stale third line (row 14) ---
# The page entry at 0x10A00 is the costume encyclopedia. Its frame only writes borders and its own
# rows; the row that keeps the change menu detail page's leftovers is made of the fixed tiles
# 0x8D..0x9C (VRAM 0x88D0..0x89CF under both tile-addressing modes). The page itself never uses that
# range - its glyph list starts at 0xAD and its frame tiles are 0x28..0x3C - so blanking the 16 tiles
# at page entry removes the leftovers without touching a label. The uploader is the page's own
# `CALL 09DD` (A=0x42, source in the current bank 4); the zero source is the 96-byte ROM run at
# 0x13661 (bank 4 CPU 0x7661), copied 3 times as 96+96+64 bytes.
#
# The cave is entered with CALL +0x61 from 0x10A00; it must finish with RET so control resumes at
# 0x4A03 with the pushed return address consumed. An earlier JP 0x4A03 left that return address on
# the stack, so the page routine ran twice: its stale RET re-entered 0x4A03 with clobbered registers
# and a bogus glyph upload overwrote the CHG-list name tiles (E0..E7), the frame corner tiles (04..06)
# and F6/F7. RET is the root fix for that double execution (D44).
BYTES += [
    (0x10A00, bytes.fromhex("21 27 5E"), bytes.fromhex("CD 61 00"),
     "encyclopedia: page entry -> blank the stale row-14 tiles"),
    (0x61, bytes(48),
     bytes.fromhex("3E 42 21 61 76 11 D0 88 01 60 00 CD DD 09 "
                   "3E 42 21 61 76 11 30 89 01 60 00 CD DD 09 "
                   "3E 42 21 61 76 11 90 89 01 40 00 CD DD 09 "
                   "21 27 5E C9 00 00"),
     "encyclopedia: blank VRAM 88D0..89CF (tiles 8D..9C), then RET to the page entry"),
]

# The costume-info page's graphics upload writes the change menu's first font tile over VRAM 0x9000,
# where every empty cell points. The exact 16-byte tile is at file 0xAA3AB; blanking the source stops
# the grid of `x` at the upload, independently of the page-entry cave above.
BYTES += [
    (0xAA3AB, bytes.fromhex("00 00 00 00 30 30 00 00 78 78 10 10 28 28 44 44"),
     bytes(16), "costume info: blank the tile-00 glyph source"),
]

# The status-detail page has the same blank-tile contract: every empty cell is tile 0x00, but the
# pause-menu graphics leave a diagonal glyph there. Its setup at file 0x314A7 uploads graphics and the
# status glyph list, then calls 0x5B27; that call is replaced by a cave which blanks VRAM 0x9000 through
# the game's own 0x09DD uploader, runs 0x5B27, and resumes at 0x54BD. The cave and its zero source sit
# in bank 12's zero tail. The 14 NOPs used to blank tile 02 as well: that is the cursor arrow of every menu,
# which this page also shows beside the name, and nothing loads it again (D67).
BYTES += [
    (0x314BA, bytes.fromhex("CD 27 5B"), bytes.fromhex("CD C6 78"),
     "status page: blank stale tile 00 at entry"),
    (0x338C6, bytes(51),
     bytes.fromhex("3E 42 21 20 79 11 00 90 01 10 00 CD DD 09 "
                   "00 00 00 00 00 00 00 00 00 00 00 00 00 00 "
                   "21 40 79 11 B0 8F 01 30 00 2A 12 13 0B "
                   "78 B1 20 F8 CD 27 5B C3 BD 54"),
     "status page: blank tile 00, restore H/P/T, run 5B27, resume 54BD"),
    (0x33940, bytes(48), bytes.fromhex(
        "00 00 62 62 62 62 62 62 7E 7E 62 62 62 62 62 62 "
        "00 00 FC FC 66 66 66 66 64 64 78 78 60 60 F0 F0 "
        "00 00 7E 7E D8 D8 18 18 18 18 18 18 18 18 10 10"),
     "status page: H/P/T font tiles (0x48/0x50/0x54)"),
]

# The pause-menu cursor arrow is tile 02 in the 0x8800 tile-data window (VRAM 0x9020). This VBlank hook puts
# it back on the pause menu and the CHG list. It knows them by the tile numbers of the old capital labels, so
# it only works in the 2 MiB build; the main build relies on the status page leaving the tile alone (D67).
# The info page's name/border corruption was the doubled page entry fixed at the row-14 cave above (D44); its glyph upload is the game's native call again.
BYTES += [
    (0x0040, bytes.fromhex("C3 D6 C8"), bytes.fromhex("C3 7F 3F"),
     "menu cursor: VBlank hook restores cursor on pause and CHG screens"),
    (0x3F7F, bytes(78), bytes.fromhex(
        "F5 E5 D5 C5 FA 20 98 FE 0E 20 35 FA 22 98 FE 50 28 11 "
        "FE AA 28 02 18 28 "
        "00 00 00 00 00 00 00 00 00 00 00 "
        "FA C5 D1 5F FA C6 D1 57 7A D6 98 FE 04 30 03 3E 02 12 "
        "21 D0 3F 11 20 90 06 10 CD C6 3F "
        "C1 D1 E1 F1 C3 D6 C8 "
        "2A 12 13 05 20 FA C9"),
     "menu cursor: VBlank cave (restore cursor tile and cursor cell)"),
    (0x3FD0, bytes(16), bytes.fromhex(
        "00 00 C0 C0 F0 F0 FC FC FF FF FC FC F0 F0 C0 C0"),
     "menu cursor: arrow tile 02 source"),
]

# 2) The log loads this relocated alphabet, not the original at 12B95.
# Keep the GOT count at 92..94 and CUSTOM at A7..AC.
ORDER_MADE = {
    "name": "order/possession panel (order made)",
    "relocate": (0x13C4D, 0x36BF9),
    "base": 0x92,
    # Keep the shared runs 0x11890/0x11894 unchanged: under this list their tiles 0x92..0x94
    # spell GOT and 0x95..0x9A spell CUSTOM; under the equipment page's 0x13C80 list the same
    # tiles spell BDG and ACCESS. The tailors' two extra runs use the appended slots 9..15.
    "raw_glyphs": bytes.fromhex("20 01 72") + b"GOTCUSTOMYAN RDE".ljust(21) + b"\0",
    "raw": [],
}
SCREENS.append(ORDER_MADE)

# 3) Druaga floor banner list: `フロア` -> FLR (in place) and `なにもありません` -> NOTHING (8 tiles).
DRUAGA_PANEL = {
    "name": "Druaga floor banner panel",
    "relocate": (0x13D59, 0x36965),
    "base": 0x30,
    "raw_glyphs": bytes.fromhex(
        "20 01 10"
        "F5 9C 74 B0 E7 C9 5F 8F 9E C5 C6 D3 B1 D8 CF BE DD"
        "4E 4F 54 48 49 47 20 46 4C 52"
        "00"),
    "raw": [
        (0x12D69, bytes.fromhex("08 39 3A 3B 3C 3D 3E 3F 40"),
         "41 42 43 44 45 41 46 47", "Druaga empty line -> NOTHING"),
    ],
}
SCREENS.append(DRUAGA_PANEL)

# The personality-change result screens in bank 11 use a shared 34-glyph upload list at tile 0x2B and five-cell
# label rows. The boy and girl each have six trait rows; a second copy of the girl and late-game rows uses the same
# list. Keep the five-cell budget (the bar begins immediately after it) and preserve the three '?' placeholder rows.
# These records are outside the 0x00-terminated dialogue corpus, so insert.py never sees them.
RESULT_GLYPHS_JP = bytes.fromhex(
    "BD C5 B5 CB AE B3 B7 DD C8 AF B9 C2 F1 B0 7B D3 B2 D4 D8 C9 0E C1 AC D2 DB 0D DC D9 C0 AD C4 11 BE 3F")
RESULT_GLYPHS_EN = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ????????"
assert len(RESULT_GLYPHS_JP) == len(RESULT_GLYPHS_EN) == 34
for _at in (0x2F964, 0x2F9EC):
    BYTES.append((_at, RESULT_GLYPHS_JP, RESULT_GLYPHS_EN, "personality result: English glyph list"))


def _result_row(text):
    """Five cells, right-aligned against the left edge of the trait bar."""
    assert 1 <= len(text) <= 5 and all("A" <= c <= "Z" for c in text)
    return bytes([5] + [0] * (5 - len(text)) + [0x2B + ord(c) - ord("A") for c in text])


_RESULT_MALE = (
    ("05 00 00 2B 2C 2D", "KIND"),
    ("05 2E 2F 30 31 32", "FUNNY"),
    ("05 00 33 34 35 36", "EAGER"),
    ("05 00 00 37 38 39", "DARK"),
    ("05 2D 3A 3B 3C 3D", "CARE"),
    ("05 00 3A 3E 3F 31", "KEEN"),
)
_RESULT_FEMALE = (
    ("05 00 00 2B 2C 2D", "KIND"),
    ("05 00 2D 40 41 42", "PLAY"),
    ("05 00 2D 3B 43 35", "CHARM"),
    ("05 00 3B 44 45 46", "MEAN"),
    ("05 00 3B 47 45 3D", "GRACE"),
    ("05 00 3A 3E 3F 31", "KEEN"),
)
_RESULT_LATE = (
    ("05 40 48 30 44 36", "LOYAL"),
    ("05 00 49 3A 4A 40", "PALS"),
    ("05 00 00 3C 4B 3B", "WILD"),
)
for _base, _rows in ((0x2F8D1, _RESULT_MALE), (0x2F901, _RESULT_FEMALE),
                     (0x2F931, _RESULT_LATE), (0x2F989, _RESULT_FEMALE),
                     (0x2F9B9, _RESULT_LATE)):
    for _index, (_old, _english) in enumerate(_rows):
        BYTES.append((_base + 6 * _index, bytes.fromhex(_old), _result_row(_english),
                      f"personality result: {_english} row"))
