"""item_names.py: give the short item names their full English wording.

The item names are packed into 3-8 byte slots in bank 9 (`0x2577E`..), which forced abbreviations like `REDGM`,
`APL`, `YELGM` - they show up in the item list, the "GOT ..." message and the costume pages. Each name is addressed
by a 16-bit pointer table at file **0x253F8** (CPU addresses into bank 9: file = 0x24000 + (addr - 0x4000)), so a
longer name can be written into bank 9's zero tail (0x275A4+) and its table entry repointed.

Only the names listed in WANTED are touched; each is validated against the Japan dump's own string first, so a table
shift stops the build instead of renaming the wrong item.

    python -X utf8 tools/item_names.py            # patch build/topnd_en.gbc
    python -X utf8 tools/item_names.py --check    # validate only
    python -X utf8 tools/item_names.py --list     # show every item name with its slot
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

TABLE = 0x253F8        # 16-bit pointers, one per item
BANK9 = 0x24000        # bank 9's file base
CPU9 = 0x4000
TAIL = 0x275A4         # bank 9's zero tail
TAIL_END = 0x28000

# index -> (Japan text, English). The index is the item's row in the table.
WANTED = {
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
}


class ItemError(Exception):
    pass


def names(dump):
    """[(table offset, file offset, jp text)] for every item name."""
    out = []
    at = TABLE
    while True:
        ptr = dump[at] | (dump[at + 1] << 8)
        if not (CPU9 <= ptr < 0x8000):
            break
        f = BANK9 + (ptr - CPU9)
        out.append((at, f, bytes(dump[f:dump.find(b"\x00", f)])))
        at += 2
        if at > TABLE + 0x400:
            raise ItemError("the item table runs away - the layout changed")
    return out


def encode_jp(text):
    """Encode a Japan string with the solved character table (the ROM is not UTF-8)."""
    rev = {}
    for code, ch in cs.CMAP.items():
        if isinstance(code, int) and isinstance(ch, str) and len(ch) == 1:
            rev.setdefault(ch, code)
    out = bytearray()
    for ch in text:
        if ch not in rev:
            raise ItemError(f"{ch!r} is not in the character table")
        out.append(rev[ch])
    return bytes(out)


def apply(image, dump):
    """Write the WANTED names into `image`, relocating each into the tail. Returns the number changed."""
    rows = names(dump)
    if len(rows) < 40:
        raise ItemError(f"only {len(rows)} item names found - the table moved?")
    tail = TAIL
    changed = 0
    for index, (jp_text, english) in WANTED.items():
        if index >= len(rows):
            raise ItemError(f"item {index} is past the end of the table ({len(rows)} entries)")
        table_at, off, jp = rows[index]
        # compare the DECODED text: the table has more than one code for some kana (ー is 0x2C or 0xB0), so a byte
        # comparison rejects a perfectly good match
        got = cs.decode(jp, 0)
        if got != jp_text:
            raise ItemError(f"item {index} at {off:#07x} is {got!r}, expected {jp_text!r} - the table shifted")
        payload = english.encode("ascii") + b"\x00"
        if len(payload) > 24:
            raise ItemError(f"item {index} {english!r} is too long for one list row")
        if tail + len(payload) > TAIL_END:
            raise ItemError("bank 9's zero tail is full")
        if any(image[tail + k] or dump[tail + k] for k in range(len(payload))):
            raise ItemError(f"tail {tail:#07x} is not free")
        image[tail:tail + len(payload)] = payload
        new = CPU9 + (tail - BANK9)
        image[table_at] = new & 0xFF
        image[table_at + 1] = new >> 8
        print(f"  item {index:2d} {english:<12} {off:#07x} -> {tail:#07x}")
        tail += len(payload)
        changed += 1
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    dump = ROM.read_bytes()
    image = bytearray(BUILD.read_bytes())
    if args.list:
        rows = names(dump)
        for i, (_, off, jp) in enumerate(rows):
            en = bytes(image[off:image.find(b"\x00", off)])
            print(f"{i:3d} {off:#07x} slot {len(jp):2d} jp {jp.decode('utf-8', 'replace'):<10} en {en.decode('ascii', 'replace')!r}")
        print(f"== {len(rows)} item names")
        return

    changed = apply(image, dump)
    import insert
    insert.fix_checksum(image)
    print(f"== {changed} item name(s) rewritten")
    if args.check:
        print("== check only, nothing written")
        return
    BUILD.write_bytes(bytes(image))
    print(f"== wrote {BUILD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
