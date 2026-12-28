"""repoints.py: the data half of `tools/repoint.py`, and the single place a relocate/re-point is declared.

This file answers three questions for every structure that needs one, in data rather than in a program:

  1. **where** the free space is (`Region`) and **how** an address into it is written (`kind`);
  2. **what** to write there (`MOVED` payloads, `IN_PLACE` rewrites);
  3. **which sites** address it - given explicitly, or discovered from the record shape the format documents.

Adding the next screen is a table entry: declare a region (or reuse one), add the payloads, list the sites. The engine
validates all of it against the Japan dump and refuses to write if anything moved.

The rules the engine enforces, so this file only has to state facts:

  * a region must be all zero in the Japan dump - free space is claimed, never overwritten;
  * a destination must be zero in the dump **and** still zero in the build;
  * a site is rewritten only while its bytes are still exactly the dump's.

Pointer encodings: `u16` = `lo hi` of a 0x4000-window address; `rec24` = `lo hi bank`.

Order matters only inside a region: payloads are bump-allocated in the order they are listed, and the current order is
what the shipped beta19 ROM was built with, so changing it moves every later payload (and its sites will follow, but
the ROM will differ). Keep it when adding entries.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from repoint import Region, Relocate, Rewrite, find_rec24_sites, read_ptr_table  # noqa: E402

# ----------------------------------------------------------------------------------------------------------------
# World map place names (docs/re/menu.md, "The map screen's place names")
#
# The names are ordinary 0x00-terminated code strings in bank 1 at 0x4DE7..0x4EC8, addressed from each map record
# (`17 x y 22 04 lo hi 01` / `24 08 lo hi 01`) and from the 30-entry 3-byte array at 0x32613. The banner is ~14 cells
# wide and the original names are 2..8 glyphs, so English is capped at 8: the distinctive word only, never a misspelling.
# ----------------------------------------------------------------------------------------------------------------

# Reserve the rest for the VWF display-copy wrapper. A zero terminator is occupied.
BANK1_TAIL = Region("bank 1 zero tail", bank=1, start=0x79A0, end=0x7A00, kind="rec24")
ARRAY = (0x32613, 0x32613 + 30 * 3)
RECORD_PREFIXES = (b"\x22\x04", b"\x24\x08")

# (offset, the Japanese the dump holds, the English) - these fit their slot, so nothing moves and no pointer changes.
MAP_NAMES_IN_PLACE = [
    (0x4DE7, "まじょっこの塔", "WITCH"),
    (0x4DEF, "かぜのたに", "WIND"),
    (0x4DF5, "ほのおのどうくつ", "FIRE"),
    (0x4DFE, "みずのどうくつ", "WATER"),
    (0x4E06, "だいちのどうくつ", "EARTH"),
    (0x4E15, "あくまの塔", "DEVIL"),
    (0x4E1B, "こだいいせき", "RUINS"),
    (0x4E22, "12せいざの塔", "ZODIAC"),
    (0x4E2A, "でんきのどうくつ", "THUNDER"),
    (0x4E33, "やみのどうくつ", "SHADOW"),
    (0x4E3B, "まおうのどうくつ", "DEMON"),
    (0x4E44, "せいれいのもり", "SPIRIT"),
    (0x4E4C, "カオスのどうくつ", "CHAOS"),
    (0x4E55, "ドルアーガの塔", "DRUAGA"),
    (0x4E5D, "ムスペルヘイム", "MUSPEL"),
    (0x4E6C, "ヨツンヘイム", "JOTUN"),
    (0x4E73, "ニダヴェリール", "NIDAVEL"),
    (0x4E8F, "オリーブ村", "OLIVE"),
    (0x4E95, "ユークリッド村", "EUCLID"),
    (0x4E9D, "トーティス村", "TOLTUS"),
    (0x4EA4, "しのびのさと", "NINJA"),
    (0x4EB2, "はこのなか", "BOX"),
]

# (offset, Japanese, English, how many sites must address it) - English longer than the Japanese, so it moves.
MAP_NAMES_MOVED = [
    (0x4E0F, "ふしぎな塔", "MYSTIC", 4),
    (0x4E65, "ニヴルヘイム", "NIFLHEIM", 5),
    (0x4E7B, "ヘル", "HEL", 3),
    (0x4E7E, "ビフレスト", "BIFROST", 2),
    (0x4E88, "ヴァルハラ町", "VALHALLA", 8),
    (0x4EAB, "ヴァルハラ村", "VALHALLA", 7),
]

# Left Japanese on purpose: same block, but no map record and no array entry addresses them, so they belong to a
# feature nobody has located. Translating them would be a guess about a screen nobody has seen.
MAP_NAMES_KEPT = [(0x4EB8, "バッジ"), (0x4EBC, "アクセサリー"), (0x4EC3, "をみる")]

# Free space the other build steps own, listed here so `--spaces` is the one place to look before claiming any.
# `owner` is which tool bump-allocates there; repoint must not write into those regions.
FREESPACE = [
    ("bank 3 zero tail (form descriptions, MEL)", 3, 0xFA72, 0x10000, "form_descriptions.py"),
    ("bank 4 relocated menu glyph lists", 4, 0x12AD4, 0x14000, "menu_patch.py (fixed slots)"),
    ("bank 126 free space (battle vocabulary)", 126, 0x1F8000, 0x200000, "name_patch.py"),
]

# ----------------------------------------------------------------------------------------------------------------
# Dungeon map floor indicator (bank 0x0C:0x666A and 0x6680)
#
# Under the place name the map screen prints "<n>かい / <total>" (docs/re/menu.md, "The map screen's floor
# indicator"). The layout is chosen per area by the byte table at 0x65E9 and drawn by five fixed tile runs at
# 0x666A; the tiles they use (0x38..0x41) are loaded from a 10-entry font-code list at 0x6680 that only this screen
# reads. Both blocks are rewritten together so the same runs stay the same length and nothing needs re-pointing:
#
#   0x666A  "いりぐち" -> "ENTR"     (floor 0 / entrance)
#   0x666F  "かい"     -> "F "       ("2F / 8")
#   0x6672  "ちか"     -> " B"       ("B 2F / 8", basement)
#   0x6675  "エリア"   -> "ARE"      ("2ARE / 8", area)
#   0x6679  "フロア"   -> "FLR"      ("2FLR / 8", floor)
#
# Rendered proof: work/vwf/test_mapfont.png (10 codes replaced with A..J showed "2EA / 8").
# ----------------------------------------------------------------------------------------------------------------

MAP_FLOOR_RUNS = bytes.fromhex("04 38 39 3a 3b 02 3c 00 02 00 41 03 3d 3e 38 03 40 3f 3b")
MAP_FLOOR_GLYPHS = bytes.fromhex("45 4e 54 52 46 41 52 4c 46 42")   # E N T R F A R L F B -> slots 0x38..0x41


# ----------------------------------------------------------------------------------------------------------------
# Item names (docs/status.md beta18)
#
# Packed into 3-8 byte slots in bank 9, which forced `REDGM` / `APL` / `YELGM`. Each name is addressed by a 16-bit
# pointer table at 0x253F8, so the full word moves into bank 9's zero tail and the table entry is repointed. The "GOT
# ..." messages cost nothing extra: they insert the name through the same table.
# ----------------------------------------------------------------------------------------------------------------

BANK9_TAIL = Region("bank 9 zero tail", bank=9, start=0x275A4, end=0x27AE0, kind="u16")
ITEMS_TABLE = 0x253F8

# item index -> (the Japanese the dump holds, the English). The index is the item's row in the table.
ITEM_NAMES = {
    7: ("レッドグミ", "RED GEL"),
    8: ("ピンクグミ", "PINK GEL"),
    9: ("イエローグミ", "YELLOW GEL"),
    10: ("ホワイトグミ", "WHITE GEL"),
    11: ("ゴールドグミ", "GOLD GEL"),
    12: ("ブルーグミ", "BLUE GEL"),
    13: ("グリーングミ", "GREEN GEL"),
    14: ("パープルグミ", "PURPLE GEL"),
    15: ("ブラックグミ", "BLACK GEL"),
    16: ("シルバーグミ", "SILVER GEL"),
    33: ("りんご", "APPLE"),
    34: ("チーズ", "CHEESE"),
    35: ("ゆでたまご", "BOILED EGG"),
    38: ("とうふステーキ", "TOFU STEAK"),
    39: ("ハンバーガー", "HAMBURGER"),
    41: ("やさいサラダ", "VEG SALAD"),
    42: ("にこみうどん", "UDON"),
    44: ("ローストンカツ", "CUTLET"),
    45: ("おすし", "SUSHI"),
    46: ("スキヤキ", "SUKIYAKI"),
    47: ("ふぐちり", "FUGU POT"),
    # Four equipment families had been abbreviated to eight-character codes.
    # Their shared item-table entries feed both menus and dynamic item dialogue.
    51: ("つよイヤリングF", "STR EARRING F"),
    52: ("みをまもリングF", "DEF RING F"),
    53: ("かしこブローチF", "WIS BROOCH F"),
    54: ("はやいスカーフF", "SPD SCARF F"),
    55: ("つよイヤリングE", "STR EARRING E"),
    56: ("みをまもリングE", "DEF RING E"),
    57: ("かしこブローチE", "WIS BROOCH E"),
    58: ("はやいスカーフE", "SPD SCARF E"),
    59: ("つよイヤリングD", "STR EARRING D"),
    60: ("みをまもリングD", "DEF RING D"),
    61: ("かしこブローチD", "WIS BROOCH D"),
    62: ("はやいスカーフD", "SPD SCARF D"),
    63: ("つよイヤリングC", "STR EARRING C"),
    64: ("みをまもリングC", "DEF RING C"),
    65: ("かしこブローチC", "WIS BROOCH C"),
    66: ("はやいスカーフC", "SPD SCARF C"),
    67: ("つよイヤリングB", "STR EARRING B"),
    68: ("みをまもリングB", "DEF RING B"),
    69: ("かしこブローチB", "WIS BROOCH B"),
    70: ("はやいスカーフB", "SPD SCARF B"),
    71: ("つよイヤリングA", "STR EARRING A"),
    72: ("みをまもリングA", "DEF RING A"),
    73: ("かしこブローチA", "WIS BROOCH A"),
    74: ("はやいスカーフA", "SPD SCARF A"),
    18: ("バジリスクうろこ", "BASILISK SCALE"),
    19: ("パナシーアボトル", "PANACEA BOTTLE"),
    20: ("ライフボトル", "LIFE BOTTLE"),
    21: ("ホーリィボトル", "HOLY BOTTLE"),
    22: ("ダークボトル", "DARK BOTTLE"),
    23: ("スカウトオーブ", "SCOUT ORB"),
    24: ("バトルずかん", "MONSTER BOOK"),
    25: ("ウイングドブーツ", "WINGED BOOTS"),
    26: ("かんいきがえしつ", "DRESS KIT"),
    27: ("すなおバッジ", "HONEST BADGE"),
    28: ("がんこバッジ", "STUBBORN BADGE"),
    29: ("おかしなバッジ", "STRANGE BADGE"),
    30: ("ひねくれバッジ", "TWISTED BADGE"),
    31: ("ふへんバッジ", "STABLE BADGE"),
    32: ("へんしんのいし", "MORPH STONE"),
    36: ("うめぼしおにぎり", "PLUM RICE BALL"),
    43: ("カレーライス", "CURRY RICE"),
    49: ("チャームボトル", "CHARM BOTTLE"),
    50: ("ミラクルチャーム", "MIRACLE CHARM"),
    75: ("ひみつメモ", "SECRET MEMO"),
    76: ("すいしょう", "CRYSTAL"),
    77: ("すいしょうだま", "CRYSTAL BALL"),
    78: ("かぜのもんしょう", "WIND CREST"),
    79: ("きんのボタン", "GOLD BUTTON"),
    80: ("ふしぎなつぼ", "MYSTERY POT"),
    82: ("プレゼントのはこ", "GIFT BOX"),
    84: ("しょうぞうが", "PORTRAIT"),
    85: ("ぎょたく", "FISH PRINT"),
    86: ("がくいりぎょたく", "FRAMED PRINT"),
    87: ("ティアのはな", "TIA FLOWER"),
    99: ("!イフリート", "!EFREET"),
    105: ("!ダオス", "!DHAOS"),
    107: ("!アスカ", "!ASKA"),
    112: ("ダウジングふりこ", "PENDULUM"),
    113: ("ぎんのブローチ", "SILVER BROOCH"),
    114: ("あかいせきばん", "RED SLAB"),
    115: ("くろいせきばん", "BLACK SLAB"),
    116: ("しろいせきばん", "WHITE SLAB"),
    117: ("たからのせきばん", "TREASURE SLAB"),
    119: ("うつらないかがみ", "BLANK MIRROR"),
    121: ("なりきりずかん", "COSTUME BOOK"),
    122: ("スカイバッジ", "SKY BADGE"),
    123: ("フラワーバッジ", "FLOWER BADGE"),
    124: ("ぎんのおたま", "SILVER LADLE"),
}

# Bank 9:532F is also used by dialogue. Only the eight-cell list callers
# use the alternate table. IDs here are relative to ITEMS_TABLE, as above.
ITEM_SHORT = {
    27: "HONEST", 28: "STUBBORN", 29: "STRANGE", 30: "TWISTED", 31: "STABLE",
    119: "MIRROR", 121: "CST BOOK",
    9: "YLW GEL", 10: "WHT GEL", 13: "GRN GEL", 14: "PURP GEL", 15: "BLK GEL", 16: "SLVR GEL",
    18: "B. SCALE", 19: "PANACEA", 20: "LIFE BTL", 21: "HOLY BTL", 22: "DARK BTL",
    23: "SCT ORB", 24: "MON BOOK", 25: "W. BOOTS", 26: "DRESSKIT", 32: "MORPH ST",
    35: "BOIL EGG", 36: "RICEBALL", 38: "TOFU STK", 39: "BURGER", 41: "SALAD",
    43: "CURRY", 49: "CHRM BTL", 50: "M. CHARM",
    75: "MEMO", 77: "CRYS ORB", 78: "WINDCRST", 79: "GOLD BTN", 80: "ODD POT",
    85: "PRINT", 86: "FRAMED", 87: "TIA FLWR", 112: "PENDULUM", 113: "SLV BRCH",
    114: "RED SLAB", 115: "BLK SLAB", 116: "WHT SLAB", 117: "TRS SLAB",
    122: "SKY BDG", 123: "FLWR BDG", 124: "SLV LADL",
}
for rank, letter in enumerate("FEDCBA"):
    for kind, label in enumerate(("STR ER", "DEF RG", "WIS BR", "SPD SC")):
        ITEM_SHORT[51 + rank * 4 + kind] = f"{label} {letter}"

LIST_CALLS = (0x20DDD, 0x21CA2, 0x22502, 0x22DDF, 0x22F7C, 0x27277, 0x272E0,
              0x2966C, 0x2CA12, 0x2DF95, 0x2DFF0, 0x2E1BB, 0x30439, 0x30B90,
              0x30C5E, 0x30D2C, 0x30D71, 0x30DCE, 0x317CE, 0x36E97)


def item_list_rewrites(dump, codec):
    # Same register contract as 09:532F. HL = *(7B00 + 2*A), A = 9.
    code = bytes.fromhex("6f 26 00 29 7c c6 7b 67 2a 66 6f 3e 09 c9")
    table = bytearray(dump[0x25354:0x25554])
    table[:2] = (0x7AF0).to_bytes(2, "little")
    labels = bytearray()
    for index, (_, full) in ITEM_NAMES.items():
        label = ITEM_SHORT.get(index, full)
        if not 1 <= len(label) <= 8:
            raise ValueError(f"Item {index} exceeds eight tiles: {label}")
        slot = ITEMS_TABLE - 0x25354 + 2 * index
        table[slot:slot+2] = (0x7D00 + len(labels)).to_bytes(2, "little")
        labels.extend(codec.encode(label) + b"\0")
    if len(labels) > 0x300:
        raise ValueError("Bank 9 item list overflow")
    # The battle picker uses BC for type and ID. Mirror the type-6 branch
    # of 47:4FA1 with the list pointer base, falling back for other types.
    battle = bytes.fromhex("78 fe 06 c2 a1 4f e5 d5 06 09 11 00 7b cd 78 36 42 4b 3e 09 d1 e1 c9")
    # The item picker reuses tiles 6E..79 without clearing the old map.
    # Always replace both six-cell rows, including spaces, on cursor moves.
    effects = bytearray()
    old_refs = bytearray()
    new_refs = bytearray()
    for addr, top, bottom, count in (
        (0x60F0, "HP", "HEALED", 5), (0x60FB, "TP", "HEALED", 5),
        (0x6106, "HP/TP", "HEAL", 2), (0x611C, "STATUS", "CURE", 1),
        (0x6111, "REVIVE", "ALLY", 1),
    ):
        old_refs.extend((addr.to_bytes(2, "little") + b"\x4f\0") * count)
        new_refs.extend(((0x7E00 + len(effects)).to_bytes(2, "little") + b"\x4f\0") * count)
        effects.extend(codec.encode(f"{top:<6}") + b"\x01" + codec.encode(f"{bottom:<6}") + b"\0")
    return [
        Rewrite(0x13AB27, bytes(old_refs), bytes(new_refs), "battle item effect pointers"),
        Rewrite(0x13FE00, bytes(len(effects)), bytes(effects), "battle item effect rows"),
        Rewrite(0x13AA03, bytes.fromhex("cd f7 04 a1 4f 47"), bytes.fromhex("cd f7 04 50 7f 47"),
                "battle item selector"),
        Rewrite(0x11FF50, bytes(len(battle)), battle, "battle item lookup"),
        Rewrite(0x27AE0, bytes(len(code)), code, "item list lookup"),
        Rewrite(0x27AF0, bytes(6), b"DUMMY\0", "unused item"),
        Rewrite(0x27B00, bytes(512), table, "item list pointers"),
        Rewrite(0x27D00, bytes(len(labels)), labels, "compact item names"),
        *(Rewrite(site, bytes.fromhex("cd f7 04 2f 53 09"), bytes.fromhex("cd f7 04 e0 7a 09"),
                  "eight-cell item lookup") for site in LIST_CALLS),
    ]


# Every region this step owns. Declared after the values above so each name is bound before it is listed.
BANK13_TAIL = Region("bank 13 floor-item labels", bank=13, start=0x37640, end=0x38000)
BANK5_TAIL = Region("bank 5 personality labels", bank=5, start=0x17F80, end=0x18000)
REGIONS = [BANK1_TAIL, BANK9_TAIL, BANK13_TAIL, BANK5_TAIL]


class Plan:
    __slots__ = ("regions", "rewrites", "relocations")

    def __init__(self, regions, rewrites, relocations):
        self.regions, self.rewrites, self.relocations = regions, rewrites, relocations


def plan(dump, codec):
    """Build the plan for `dump`. `codec` supplies `decode`/`encode`/`english` (charmap + insert.ENGLISH).

    Everything is validated here, before a byte is written: the Japanese actually held at each slot, the English
    composing only from verified glyphs, and the number of sites that address each relocated name. A table shift or a
    coincidence in the site search therefore stops the build instead of renaming the wrong place.
    """
    rewrites, relocations = [], []

    for offset, japanese, english in MAP_NAMES_IN_PLACE:
        end = dump.find(b"\x00", offset)
        if end < 0:
            raise ValueError(f"{offset:#07X} has no terminator - the name table moved")
        got = codec.decode(dump[offset:end])
        if got != japanese:
            raise ValueError(f"{offset:#07X} holds {got!r}, expected {japanese!r}")
        codes = codec.encode(english)
        slot = end + 1 - offset
        if len(codes) > slot - 1:
            raise ValueError(f"{english!r} needs {len(codes)} bytes, {offset:#07X} holds {japanese!r} in {slot - 1}")
        rewrites.append(Rewrite(offset, dump[offset:end + 1], codes, f"map name {japanese} -> {english}"))

    for offset, japanese, english, expect in MAP_NAMES_MOVED:
        end = dump.find(b"\x00", offset)
        got = codec.decode(dump[offset:end])
        if got != japanese:
            raise ValueError(f"{offset:#07X} holds {got!r}, expected {japanese!r}")
        if len(english) > 8:
            raise ValueError(f"{english!r} is {len(english)} characters; the banner takes 8")
        sites = find_rec24_sites(dump, offset, bank=BANK1_TAIL.bank, prefixes=RECORD_PREFIXES, array=ARRAY)
        if len(sites) != expect:
            raise ValueError(f"{japanese!r} is addressed from {len(sites)} sites, expected {expect}: "
                             f"{[hex(s) for s in sites]}")
        relocations.append(Relocate(BANK1_TAIL, codec.encode(english) + b"\x00",
                                    f"map name {japanese} -> {english}", sites))

    rewrites.append(Rewrite(0x3266A, dump[0x3266A:0x3267D], MAP_FLOOR_RUNS, "dungeon floor tile runs"))
    rewrites.append(Rewrite(0x32680, dump[0x32680:0x3268A], MAP_FLOOR_GLYPHS, "dungeon floor glyph codes"))

    # Item names. The table has more than one code for some kana (ー is 0x2C or 0xB0), so the Japanese is compared
    # DECODED - a byte comparison rejects a perfectly good match and was a real defect in the old tool.
    rows = read_ptr_table(dump, ITEMS_TABLE, BANK9_TAIL.bank)
    if len(rows) < 40:
        raise ValueError(f"only {len(rows)} item names found - the table moved?")
    for index, (japanese, english) in ITEM_NAMES.items():
        if index >= len(rows):
            raise ValueError(f"item {index} is past the end of the table ({len(rows)} entries)")
        entry_at, off, _raw = rows[index]
        got = codec.decode(dump[off:dump.find(b"\x00", off)])
        if got != japanese:
            raise ValueError(f"item {index} at {off:#07X} is {got!r}, expected {japanese!r} - the table shifted")
        payload = codec.encode(english) + b"\x00"
        if len(payload) > 24:
            raise ValueError(f"item {index} {english!r} is too long for one list row")
        relocations.append(Relocate(BANK9_TAIL, payload, f"item {index} {english}", [entry_at]))

    from dungeon_items import ITEMS
    for index, (japanese, english) in enumerate(ITEMS):
        entry_at = 0x34B26 + index * 2
        pointer = int.from_bytes(dump[entry_at:entry_at + 2], "little")
        if not 0x4000 <= pointer < 0x8000:
            raise ValueError(f"invalid floor-item pointer {index}")
        off = 0x30000 + pointer
        got = codec.decode(dump[off:dump.index(0, off)])
        if got != japanese:
            raise ValueError(f"floor item {index}: {got!r}, expected {japanese!r}")
        relocations.append(Relocate(BANK13_TAIL, codec.encode(english) + b"\0",
                                    f"floor item {index}: {english}", [entry_at]))
    from personality_labels import LABELS
    for index, (japanese, english) in enumerate(LABELS):
        entry_at = 0x145BF + index * 2
        pointer = int.from_bytes(dump[entry_at:entry_at + 2], "little")
        off = 0x10000 + pointer
        if not 0x4000 <= pointer < 0x8000 or codec.decode(dump[off:dump.index(0, off)]) != japanese:
            raise ValueError(f"personality label {index} moved")
        relocations.append(Relocate(BANK5_TAIL, codec.encode(english) + b"\0",
                                    f"personality label {index}: {english}", [entry_at]))
    dummy_at = int.from_bytes(dump[0x25354:0x25356], "little") + 0x20000
    if codec.decode(dump[dummy_at:dump.index(0, dummy_at)]) != "ダミー":
        raise ValueError("bank-9 placeholder label moved")
    relocations.append(Relocate(BANK9_TAIL, codec.encode("DUMMY") + b"\0",
                                "bank-9 placeholder label", [0x25354]))
    rewrites.extend(item_list_rewrites(dump, codec))
    return Plan(REGIONS, rewrites, relocations)
