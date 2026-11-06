"""map_names.py: the map screen's place names - the banner the world map draws.

The map screen prints the current location's name one glyph per BG tile, exactly the way the dialogue prints a line: it
takes a character-code string and uploads font(code) into consecutive tiles. The strings are ordinary 0x00-terminated
codes in bank 1 at 0x4DE7..0x4EC8, and each one is addressed from the map's own record (17 x y 22 04 lo hi 01), with a
second pointer array at 0x32613. The player saw the world map's オリ-ブ村 this way (work/play/run_ss5), and the banner is
not a glyph list with baked tiles - it uploads whatever codes the string holds, which is why ASCII works there.

Two rules, chosen for what cannot corrupt data:

  * a name whose English fits the Japanese byte length is written IN PLACE and zero-padded, so no pointer moves;
  * a name that needs more room is relocated into bank 1's free tail at 0x79A0 (1632 zero bytes, past the last byte the
    bank uses) and every site that addresses it is rewritten only after the old three bytes are checked byte for byte.

The banner is about fourteen cells wide and the original names are 2..8 glyphs, so 8 characters is the cap; a name that
does not fit is given a shorter word, never a misspelling.

    python -X utf8 tools/map_names.py --apply     # patch build/topnd_en.gbc in place
    python -X utf8 tools/map_names.py             # report only
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert  # noqa: E402
import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

FREE_AT = 0x79A0             # bank 1's zero tail; the bank's last used byte is 0x799F
FREE_END = 0x8000
ARRAY = (0x32613, 0x32613 + 30 * 3)   # the 30-entry 3-byte pointer array, in name order
PREFIXES = (b"\x22\x04", b"\x24\x08")  # the two record shapes that carry a name pointer
MAX_CHARS = 8

# Names that fit their slot: (offset, the Japanese the dump holds, the English).
IN_PLACE = [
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
    (0x4E9D, "トーティス村", "TORTIS"),
    (0x4EA4, "しのびのさと", "NINJA"),
    (0x4EB2, "はこのなか", "BOX"),
]

# Names whose English is longer than the Japanese: (offset, Japanese, English, how many sites address it).
MOVED = [
    (0x4E0F, "ふしぎな塔", "MYSTIC", 4),
    (0x4E65, "ニヴルヘイム", "NIFLHEIM", 5),
    (0x4E7B, "ヘル", "HEL", 3),
    (0x4E7E, "ビフレスト", "BIFROST", 2),
    (0x4E88, "ヴァルハラ町", "VALHALLA", 8),
    (0x4EAB, "ヴァルハラ村", "VALHALLA", 7),
]

# Left Japanese on purpose: the tail of the same block, but no map record and no entry of the 0x32613 array addresses
# them, so they belong to a feature nobody has located. Translating them would be a guess about a screen nobody has seen.
KEPT = [(0x4EB8, "バッジ"), (0x4EBC, "アクセサリー"), (0x4EC3, "をみる")]


class MapNameError(Exception):
    pass


def encode(text):
    out = bytearray()
    for ch in text:
        if ch not in insert.ENGLISH:
            raise MapNameError(f"{ch!r} is not a verified English character")
        out.append(insert.ENGLISH[ch])
    return bytes(out)


def japanese_at(data, offset):
    end = data.find(b"\x00", offset)
    return cs.decode(data[offset:end], 0), end + 1 - offset


def sites_for(dump, addr):
    """Every three-byte pointer to addr in bank 1, validated by the record shape or the array it sits in."""
    pat = bytes([addr & 0xFF, addr >> 8, 0x01])
    sites, i = [], dump.find(pat)
    while i >= 0:
        if ARRAY[0] <= i < ARRAY[1] or dump[i - 2:i] in PREFIXES:
            sites.append(i)
        i = dump.find(pat, i + 1)
    return sites


def plan(dump):
    """-> (writes, pointers): [(offset, bytes)] and [(site, old3, new3)], all validated against the dump."""
    writes, pointers = [], []
    for offset, jp, en in IN_PLACE:
        got, length = japanese_at(dump, offset)
        if got != jp:
            raise MapNameError(f"{offset:#07x} holds {got!r}, expected {jp!r}")
        codes = encode(en)
        if len(codes) > length - 1:
            raise MapNameError(f"{en!r} needs {len(codes)} bytes, {offset:#07x} holds {jp!r} in {length - 1}")
        writes.append((offset, codes + b"\x00" * (length - len(codes))))

    if any(dump[FREE_AT:FREE_END]):
        raise MapNameError("bank 1's free tail is not zero - refusing to relocate names into it")

    next_free = FREE_AT
    for offset, jp, en, expect in MOVED:
        got, _length = japanese_at(dump, offset)
        if got != jp:
            raise MapNameError(f"{offset:#07x} holds {got!r}, expected {jp!r}")
        if len(en) > MAX_CHARS:
            raise MapNameError(f"{en!r} is {len(en)} characters; the banner takes {MAX_CHARS}")
        sites = sites_for(dump, offset)
        if len(sites) != expect:
            raise MapNameError(f"{jp!r} is addressed from {len(sites)} sites, expected {expect}: "
                               f"{[hex(s) for s in sites]}")
        codes = encode(en) + b"\x00"
        if next_free + len(codes) > FREE_END:
            raise MapNameError("bank 1's free tail is too small")
        writes.append((next_free, codes))
        new = bytes([next_free & 0xFF, next_free >> 8, 0x01])
        for site in sites:
            pointers.append((site, bytes([offset & 0xFF, offset >> 8, 0x01]), new))
        next_free += len(codes)
    return writes, pointers


def apply(image, dump):
    """Write the names into image (a bytearray build) and re-point the relocated ones."""
    writes, pointers = plan(dump)
    for offset, payload in writes:
        if bytes(image[offset:offset + len(payload)]) != dump[offset:offset + len(payload)]:
            raise MapNameError(f"{offset:#07x} is not the Japan dump in the build (stale offset?)")
        image[offset:offset + len(payload)] = payload
    for site, old, new in pointers:
        if bytes(image[site:site + 3]) != old:
            raise MapNameError(f"pointer at {site:#07x} reads {bytes(image[site:site + 3]).hex(' ')}, "
                               f"expected {old.hex(' ')}")
        image[site:site + 3] = new
    return writes, pointers


def verify(built):
    """Read every map name back out of the build the way the game would, and fail if any is not its English."""
    dump = ROM.read_bytes()
    bad = []
    for offset, jp, en in IN_PLACE:
        got, _ = japanese_at(built, offset)
        if got != en:
            bad.append(f"{offset:#07x} reads {got!r}, expected {en!r}")
    for offset, jp, en, _expect in MOVED:
        # follow the pointer the build actually holds at each site that addressed the Japanese
        targets = set()
        for site in sites_for(dump, offset):
            targets.add(built[site] | (built[site + 1] << 8))
        if not targets:
            bad.append(f"{jp!r}: no pointer site left")
        for target in sorted(targets):
            got, _ = japanese_at(built, target)
            if got != en:
                bad.append(f"{jp!r} -> {target:#07x} reads {got!r}, expected {en!r}")
    if bad:
        raise MapNameError("; ".join(bad))
    return f"{len(IN_PLACE) + len(MOVED)} names ({len(MOVED)} relocated)"


def main():
    dump = ROM.read_bytes()
    writes, pointers = plan(dump)
    for offset, jp, en in IN_PLACE:
        print(f"  {offset:#07x} {jp:<9} -> {en}")
    for offset, jp, en, expect in MOVED:
        sites = sites_for(dump, offset)
        print(f"  {offset:#07x} {jp:<9} -> {en:<9} (moved, {len(sites)} pointers)")
    for offset, jp in KEPT:
        print(f"  {offset:#07x} {jp:<9} -> left Japanese (no pointer addresses it)")
    if "--apply" not in sys.argv:
        print(f"== {len(IN_PLACE) + len(MOVED)} map name(s), {len(pointers)} pointer(s) - report only")
        return
    if not BUILD.is_file():
        raise SystemExit(f"{BUILD} does not exist - run tools/build.py first")
    image = bytearray(BUILD.read_bytes())
    apply(image, dump)
    BUILD.write_bytes(bytes(image))
    print(f"== map names: {len(IN_PLACE)} in place, {len(MOVED)} moved, {len(pointers)} pointer(s)")


if __name__ == "__main__":
    main()
