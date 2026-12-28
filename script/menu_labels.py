"""Fixed menu labels in the bold font, upper and lower case (D57, D61). tools/label_tiles.py draws and installs them.

These labels are not strings. Each page uploads a glyph list to a block of tiles, and its rows hold tile numbers. The
2 MiB base spells them one letter per tile (script/menu.py, tools/shop_list.py). The main build replaces that lettering:
every label is drawn as a small picture, a few tiles long, into the tiles the page's own list used to fill.

A label is (address of its first cell, cells it may use, text). Unused cells become blank. A text that starts with ">"
is set against the right edge. PIN keeps the tile numbers a row already has, for runs that two pages share.
Every tile of a page's list is reused unless a row in `keep` still shows it, or `only` names the tiles that are free.
`extra` adds tiles outside the list. Each of them was proven free: filled with garbage whenever the page opened, it never
came into view and nothing else wrote to it, over some hundred random walks through the menus (D61).
"""
PIN = "pin"
RUN = "run"                 # the byte before the label is a count, and the label must stay inside that run


def runs(*items):
    """Labels at the start of a count-prefixed run: (address of the count byte, cells, text)."""
    return [(at + 1, cells, text, RUN) for at, cells, text in items]


def traits(at, *names):
    """Personality rows: five cells, right-aligned against the bar that follows."""
    return runs(*((at + 6 * i, 5, ">" + name) for i, name in enumerate(names)))


# Compact result bars share 33 tiles. Open = Honest, Keen = Curious.
BOY = "Open", "Fun", "Fiery", "Dark", "Kind", "Keen"
GIRL = "Open", "Play", "Allure", "Mean", "Care", "Keen"
KLUE = "Loyal", "Pal", "Wild"
ELEMENTS = "Earth", "Water", "Fire", "Wind", "Thunder", "Light", "Dark", "Physical", "All"


def affinities(word, rows):
    """'Weak to fire' and so on. The two words are separate labels, so that all 27 lines share twelve pictures."""
    out = []
    for (at, cells), element in zip(rows, ELEMENTS):
        out += [(at + 1, 4, word), (at + 5, cells - 4, element)]
    return out


# Tiles that only other pages use.
FREE = range(0xD3, 0xDD)

# Inclusive tile reservations for the fixed-picture allocator. These are
# conservative envelopes around changing text and artwork, including padding.
# They are not a claim that every slot is used simultaneously. Keep page
# coverage explicit even for pages with only shared graphics.
RESERVED = {
    "pause menu": ((0x20, 0x3F), (0xE0, 0xEB)),
    "skills": ((0x20, 0x83), (0xE0, 0xEB)),       # 39124 list, 393E1 help
    "equipment": ((0x20, 0x7B), (0xE0, 0xEB)),    # 22DCE five names + 22EB3 help
    "items": ((0x20, 0x83), (0xE0, 0xEB)),        # 20DCC eight names + 20EC6 help
    "party order": ((0x20, 0x43), (0xE0, 0xEB)),
    "tactics": ((0x20, 0x83), (0xE0, 0xEB)),
    "status": ((0x20, 0x77), (0xE0, 0xEB)),       # 31679 form, 31920 description
    "memory stone save": ((0x20, 0x2B),),          # 2D784 three names
    "load a save": ((0x76, 0x81),),                # 35DC1 three names
    "costume book": ((0x20, 0x9C), (0xE0, 0xEB)), # 10CEE name and help buffers
    "title": ((0x20, 0x4F),),
    "shop": ((0x20, 0x63), (0xE0, 0xEB)),         # 224F1 four names + 22449 help
    "sound test": ((0xE0, 0xEB),),
    "monster data": ((0x20, 0x70),),               # 270E1, 2726B, 272D4
    "Secret Memo": ((0x20, 0xCF),),
    "tailor": ((0x20, 0x4F), (0x60, 0x8C), (0xE0, 0xEB)),
    "link trade": ((0x20, 0x5F), (0x90, 0xB1)),   # 2E152, 2E096, 2DF89, 2DFE4
    "game suspended": ((0xE0, 0xEB),),
    "form change": ((0x20, 0x77), (0xE0, 0xEB)),
    "costume change": ((0x20, 0x56), (0x58, 0x8D), (0x90, 0x96), (0x98, 0xA2), (0xE0, 0xEB)),
    "tailor's order log": ((0x20, 0x91),),         # 36E66 twelve names + 36E0B help
    "printer": ((0x23, 0x2A),),                    # 3561E, 356E8
    "Tower of Druaga": ((0x20, 0x2F),),            # 36A6F sixteen cells
    "name entry": ((0x20, 0x53),),
    "battle result": ((0x57, 0x6E), (0x77, 0x8E)),
    "personality result": ((0x20, 0x2A),),         # 2EB21 copies B0 bytes to 9200
    "personality result, girl": ((0x20, 0x2A),),
}

PAGES = [
    {"name": "pause menu", "list": 0x11661, "extra": FREE, "labels": [
        (0x115DA, 4, "Food"), (0x115E3, 4, "Gald"),
        *runs((0x1160E, 5, "Skills"), (0x11614, 5, "Equip"), (0x1161A, 5, "Items"), (0x11620, 5, "Party"),
              (0x11626, 4, "Tactics"), (0x1162B, 5, "Status"), (0x11631, 5, "Suspend"), (0x11637, 2, ">Lv"),
              (0x1163A, 4, ">Next"))]},
    {"name": "skills", "list": 0x13B00, "keep": [(0x11766, 6)], "labels": [
        (0x116A0, 3, "Skills"), (0x1176C, 11, " Registered"), (0x11779, 6, ">Press"), (0x11780, 8, " A to use"),
        (0x1178C, 12, " Set skills"), (0x1179A, 15, "Auto pick skill"),
        *runs((0x11744, 4, "One"), (0x11749, 4, "All"), (0x1174E, 6, "Select"), (0x11755, 8, "Nothing here"),
              (0x1175E, 6, "Unset"))]},
    {"name": "equipment", "list": 0x13C80, "labels": [
        (0x11891, 3, "Badge", PIN), (0x11895, 6, "Accessory", PIN),
        (0x117EB, 3, "Equip"), (0x117F6, 3, "Equip"), (0x117FA, 3, "Off"),
        *runs((0x1189B, 6, "Costume"), (0x118A2, 4, "Atk"), (0x118A7, 4, "Def"), (0x118AC, 4, "Int"),
              (0x118B1, 4, "Agi"), (0x118B6, 3, ">Have"), (0x118BB, 8, "Nothing here"), (0x118C4, 8, "Can't equip"))]},
    {"name": "items", "list": 0x13A4B, "extra": range(0x95, 0xA0), "labels": [
        (0x11911, 3, "Items"), (0x1191C, 3, "Use"), (0x11920, 3, "Drop"),
        *runs((0x11984, 3, ">Have"), (0x11989, 8, "Nothing here"), (0x11992, 6, "Costume"), (0x11999, 3, "Badge"),
              (0x1199D, 6, "Accessory"), (0x119A4, 3, "Meds"), (0x119A8, 8, "Key items"), (0x119B1, 4, "Food"),
              (0x119B6, 3, "Tools"), (0x119BA, 8, "Collectibles"))]},
    {"name": "party order", "list": 0x11A93, "blank": 0x00, "extra": FREE, "labels": [
        (0x11A1A, 4, "Party"), (0x11A23, 4, "Party"), (0x11A28, 4, "Leader")]},
    {"name": "tactics", "list": 0x11B47, "blank": 0x00, "extra": FREE, "labels": [(0x11AA6, 4, "Tactics")]},
    # EC-FF belong to the dialogue box, which draws them anew; no menu page shows the ones named here.
    {"name": "status", "list": 0x13D00, "keep": [(0x11C17, 5)],
     "extra": (0xDB, 0xDC, 0xDD, 0xDE, 0xEC, 0xED, 0xEE, 0xEF, 0xF0, 0xF1, 0xF3, 0xF4, 0xF5,
               0xFE, 0xFF), "labels": [
        (0x11B57, 3, "Stats"), (0x11C67, 5, ">Form"), (0x11C6C, 2, ">Lv"), (0x11C85, 3, "Life"), (0x11C88, 4, "Exp"),
        *traits(0x11BA4, *BOY), *traits(0x11BD4, *GIRL), *traits(0x11C04, *KLUE),
        *runs((0x11C34, 6, ">Novice"), (0x11C3B, 5, ">Rookie"), (0x11C41, 6, ">Naive"), (0x11C48, 6, ">Able"),
              (0x11C4F, 5, ">Adept"), (0x11C55, 4, ">Master"),
              (0x11C6E, 2, ">Lv"), (0x11C77, 3, "Exp"), (0x11C7B, 5, "Next"),
              (0x11C81, 2, "CP"), (0x11C8D, 4, ">Master"), (0x11C92, 3, "Str"),
              (0x11C96, 4, "Vit"), (0x11C9B, 4, "Int"), (0x11CA0, 4, "Agi"), (0x11CA5, 4, "Lck"), (0x11CAA, 4, "Atk"),
              (0x11CAF, 4, "Def"), (0x11CB4, 6, ">Costume"), (0x11CBB, 3, ">Badge"), (0x11CBF, 6, ">Accessory"))]},
    {"name": "memory stone save", "list": 0x13F80, "labels": runs(
        (0x11DB1, 12, "Save your game?"), (0x11DBE, 2, "Lv"), (0x13FB0, 4, "Gald"), (0x13FB5, 4, "Time"))},
    {"name": "load a save", "list": 0x13F00, "labels": [
        (0x114A1, 10, "Load this file?"), *runs((0x11542, 2, "Lv"), (0x13F20, 4, "Gald"), (0x13F25, 4, "Time"))]},
    {"name": "costume book", "list": 0x11E27, "extra": FREE, "keep": [(0x11E13, 8)], "labels": [
        (0x11E03, 9, "Life Exp"), (0x11E0E, 4, "needed"),
        *runs((0x11DDF, 3, "No."), (0x11DE3, 2, "CP"), (0x11DE6, 3, "Have"), (0x11DEA, 4, "Master"),
              (0x11DF0, 17, "Needs a master costume"), (0x11E1E, 8, "No skills"), (0x13FC0, 4, "None"))]},
    # "Load a save" opens over this menu and prints the three names into 76-81 and its own labels into 82-94. Going back
    # does not load this page again, so its labels must stay out of those tiles.
    {"name": "title", "list": 0x13E00, "only": (*range(0x50, 0x76), *range(0xB8, 0xC3)), "labels": [
        (0x1143E, 10, "New game"), (0x11449, 16, "Continue (suspended)"), (0x1145A, 14, "Continue (saved)"),
        *runs((0x11468, 13, "Trade costumes"), (0x11476, 10, "Print a character"))]},
    {"name": "shop", "list": 0x1210F, "blank": 0x7A, "extra": (*range(0xB1, 0xB9), *FREE), "labels": [
        (0x12014, 3, "Buy"), (0x12018, 4, "Sell"), (0x1206A, 3, " Less"), (0x12073, 3, " More"), (0x1207B, 3, " Less"),
        (0x12084, 3, " More"), (0x120A5, 8, "Buy how many"), (0x120AD, 2, "Max"),
        (0x120B6, 8, "Sell how many"), (0x120BE, 2, "Max"),
        *runs((0x12095, 8, "Nothing here"), (0x1209E, 3, "Have"), (0x120C5, 4, "Total"), (0x120CA, 3, " Gald"),
              (0x120CE, 6, "Costume"), (0x120D5, 3, "Badge"), (0x120D9, 6, "Accessory"), (0x120E0, 3, "Meds"),
              (0x120E4, 8, "Key items"), (0x120ED, 4, "Food"), (0x120F2, 3, "Tools"), (0x120F6, 8, "Collectibles"))]},
    {"name": "sound test", "list": 0x1215B, "labels": runs(
        (0x1214C, 7, "Sound test"), (0x12154, 3, "BGM"), (0x12158, 2, "SE"))},
    {"name": "monster data", "list": 0x12356, "blank": 0x00, "extra": FREE, "keep": [(0x12198, 8)], "labels": [
        *runs((0x12169, 3, "No."), (0x1216D, 2, "Lv"), (0x12176, 3, "Exp"), (0x1217A, 3, "Gald"), (0x1217E, 4, "Type"),
              (0x12183, 8, ">Drop"), (0x1218D, 8, ">Steal")),
        *affinities("Strong", ((0x121A0, 14), (0x121AF, 13), (0x121BD, 14), (0x121CC, 13), (0x121DA, 15), (0x121EA, 14),
                               (0x121F9, 13), (0x12207, 11), (0x12213, 12))),
        *affinities("Weak", ((0x12232, 14), (0x12241, 13), (0x1224F, 14), (0x1225E, 13), (0x1226C, 15), (0x1227C, 14),
                             (0x1228B, 13), (0x12299, 11), (0x122A5, 12))),
        *affinities("Blocks", ((0x122C4, 14), (0x122D3, 13), (0x122E1, 14), (0x122F0, 13), (0x122FE, 15), (0x1230E, 14),
                               (0x1231D, 13), (0x1232B, 11), (0x12337, 12)))]},
    {"name": "Secret Memo", "list": 0x12440, "keep": [(0x12433, 10)], "labels": [
        (0x123A4, 6, "Quests"), *runs((0x1242E, 3, "No."), (0x1243D, 2, "OK"))]},
    # Some lines are set word by word here, because a word at the start of a tile can be shared between lines.
    # List names end at 4F. Description, materials and preview write 60..89.
    # Keep AB for the price leader loop at 30B89, including after a preview.
    {"name": "tailor", "list": 0x12607,
     "only": (*range(0x50, 0x60), *range(0x8D, 0xAB), *range(0xAC, 0xD2), *FREE), "labels": [
        (0x125D5, 12, "Life Exp needed:"), (0x125E3, 4, ""),
        (0x12508, 2, "1st"), (0x1250A, 12, "costume"), (0x12517, 2, "2nd"), (0x12519, 12, "costume"),
        (0x1252A, 3, "Make"), (0x1252D, 12, "what?"),
        (0x125C2, 4, "Needs"), (0x125C6, 4, "master"), (0x125CA, 10, "costume"),
        (0x125F4, 3, "Boys"), (0x125F7, 6, "only"), (0x125FE, 3, "Girls"), (0x12601, 6, "only"),
        *runs((0x12539, 3, "1st"), (0x1253E, 3, "2nd"), (0x12543, 10, "Which one?"), (0x1254E, 8, "None"),
              (0x12557, 3, "Have"), (0x1255C, 3, "Gald"), (0x12560, 3, "Make"), (0x12564, 3, "Back"),
              (0x12595, 5, "Skills"), (0x1259B, 4, "Atk"), (0x125A0, 4, "Def"), (0x125A5, 4, "Int"), (0x125AA, 4, "Agi"),
              (0x125E7, 11, "Wrong size")),
        (0x1256A, 13, "Can wear now"), (0x12579, 13, "Not ready"), (0x12588, 13, "Wrong size")]},
    {"name": "link trade", "list": 0x13FC5, "extra": range(0x80, 0x90), "labels": runs(
        (0x126AC, 3, "You"), (0x126B1, 3, "Them"), (0x126B6, 8, "Nothing here"), (0x126BF, 3, "Have"),
        (0x126C4, 14, "Choose a costume"), (0x126D3, 10, "to give."), (0x126DE, 4, "Ended"), (0x126E3, 4, "Master"),
        (0x126E8, 4, "Slave"), (0x126ED, 4, "Start"), (0x126F2, 4, "Rush"), (0x126F7, 4, "Wait"), (0x126FC, 3, "Trn"))},
    # The page explains, in Japanese: resume from the title menu; the record is erased then; to keep it, save at a stone.
    {"name": "game suspended", "list": 0x127F3, "blank": 0x00, "extra": (*range(0x35, 0x44), *FREE), "labels": runs(
        (0x12770, 15, "Game suspended."), (0x12780, 15, "Resume it from"), (0x12790, 13, "the title menu."),
        (0x1279E, 9, ""), (0x127A8, 14, "It works once."), (0x127B7, 11, "Save to keep it."), (0x127C3, 16, ""),
        (0x127D4, 14, ""))},
    {"name": "form change", "list": 0x12943, "labels": [
        (0x1282F, 4, "Change"),
        (0x128AE, 4, "Change"), (0x128B3, 3, "Back"),
        *runs((0x12915, 4, "Atk"), (0x1291A, 4, "Def"), (0x1291F, 4, "Int"), (0x12924, 4, "Agi"), (0x1293B, 7, "Form Lv"))]},
    # Six nine-tile list fields use 58..8D. Leave DA to the dot loop at 21D23.
    {"name": "costume change", "list": 0x12AD4, "blank": 0,
     "only": (0x57, 0x8E, 0x8F, 0x97, *range(0xA3, 0xDA), *range(0xDB, 0xE0)), "labels": [
        (0x12976, 3, "Wear"), (0x1297F, 2, "On"), (0x12982, 2, "Off"), (0x12985, 3, "Book"),
        (0x12AA1, 12, "Life Exp needed:"), (0x12AAF, 4, ""),
        (0x12AB4, 4, "Needs"), (0x12AB8, 4, "master"), (0x12ABC, 9, "costume"),
        *runs((0x12A45, 4, "Atk"), (0x12A4A, 4, "Def"), (0x12A4F, 4, "Int"), (0x12A54, 4, "Agi"), (0x12A6B, 2, "CP"),
              (0x12A6E, 2, "CP"), (0x12A76, 6, "Can't wear"), (0x12A88, 6, "Stats"), (0x12A8F, 8, "Back"),
              (0x12A98, 7, "Needs"), (0x12AC5, 8, "Nothing here"),
              (0x13C30, 4, "Master"), (0x13C3E, 6, "Skills"), (0x13C45, 7, "Skills")),
        (0x13C36, 5, "Wear"), (0x13C3B, 3, "Back")]},
    {"name": "tailor's order log", "list": 0x13C4D, "extra": FREE, "labels": [
        (0x12B6D, 3, "Have", PIN), *runs((0x12B71, 17, "No orders yet"), (0x12B83, 17, "Can't be ordered"))]},
    {"name": "printer", "list": 0x12CB7, "blank": 0x00, "extra": FREE, "keep": [(0x12C59, 1)], "labels": [
        (0x12BC5, 4, "Print"),
        *runs((0x12C4F, 8, "Darkness"), (0x12C5A, 6, "Print"), (0x12C61, 3, "Back"), (0x12C65, 7, "Adjust"),
              (0x12C6D, 10, "Wait...")),
        (0x12C79, 4, "Off", 0x0F), (0x12C80, 3, "Sum", 0x0F), (0x12C87, 4, "Busy", 0x0F), (0x12C8E, 3, "Err", 0x0F),
        (0x12C95, 3, "Err", 0x0F), (0x12C9C, 3, "Err", 0x0F), (0x12CA3, 6, "Low", 0x0F), (0x12CAA, 3, "Not", 0x0F),
        (0x12CB1, 5, "Ready", 0x0F)]},
    {"name": "Tower of Druaga", "list": 0x13D59, "labels": [
        (0x12CF2, 7, "Druaga"), *runs((0x12D69, 8, "Nothing here"), (0x13D80, 5, "Floor"))]},
    # The keyboard keeps one letter per key. A2-AF are blank tiles that no key uses.
    {"name": "name entry", "list": 0x13B40, "only": range(0xA2, 0xB0), "labels": [
        (0x11EF5, 4, "Mode"), (0x11F63, 4, "Mode"), (0x11F84, 4, "Done")]},
    {"name": "battle result","list": 0x2D5FE, "keep": [(0x2D5F8, 1), (0x2D5FD, 1)], "labels": [(0x2D5F9, 4, "Items")]},
    {"name": "personality result", "list": 0x2F961, "blank": 0x00, "keep": [(0x2F944, 5)], "labels": [
        *traits(0x2F8D1, *BOY), *traits(0x2F901, *GIRL), *traits(0x2F931, *KLUE)]},
    {"name": "personality result, girl", "list": 0x2F9E9, "blank": 0x00, "keep": [(0x2F9CC, 5)], "labels": [
        *traits(0x2F989, *GIRL), *traits(0x2F9B9, *KLUE)]},
]

# Single letters that stand next to each other in the shared list: H and T move right and P moves left, so that the
# two-tile words HP, TP and CP read as words. (list, {tile: (letter, side)})
SHARED_LETTERS = (0x12D87, {0xFB: ("H", "right"), 0xFC: ("P", "left"), 0xFD: ("T", "right")})
STATUS_LETTERS = 0x33940    # the status page loads its own copy of those three tiles from here
