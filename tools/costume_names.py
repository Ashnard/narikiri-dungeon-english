"""costume_names.py: one English name per costume, written to all three name tables.

The game stores costume names three times: the change-menu list (bank 9, ids 1..88 of the table at 0x25354) and the
male and female form-name tables (bank 3, 0xC18C and 0xC3A0). Translating each string inside its own Japanese slot
clipped most of them (`SWD`, `SAMR`, `HUNT`, `CLS`) and let the three copies disagree. All of them are read through
pointers, so this step repacks the string pools and re-points the tables. Every field that shows a name is eight cells.

Order: after repoint.py (which owns the rest of bank 9's table), before anything that reads the names back.

    python -X utf8 tools/costume_names.py            # patch build/topnd_en.gbc
    python -X utf8 tools/costume_names.py --check    # validate the names and the pool sizes only
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]

import charmap_solved  # noqa: E402
import insert  # noqa: E402

BUILD = ROOT / "build" / "topnd_en.gbc"
CELLS = 8
ICON = "▼"

NAMES = {
    "なりきりし": "NARIKIRI", "みならいけんし": "TRAINEE", "けんし": "SWORDMAN", "けんごう": "DUELIST",
    "さむらい": "SAMURAI", "かくとうか": "FIGHTER", "しはんだい": "TUTOR", "チャンピオン": "CHAMPION",
    "せきとり": "SUMO", "まほうつかい": "MAGICIAN", "フレアメイジ": "FIREMAGE", "アクアメイジ": "AQUAMAGE",
    "ウィンドメイジ": "WINDMAGE", "アースメイジ": "ROCKMAGE", "サンダーメイジ": "BOLTMAGE", "ソーサラー": "SORCERER",
    "ウィザード": "WIZARD", "ヒーラー": "HEALER", "クレリック": "CLERIC", "ハンター": "HUNTER",
    "レンジャー": "RANGER", "アーチャー": "ARCHER", "とうぞく": "THIEF", "おおどろぼう": "BANDIT",
    "アサシン": "ASSASSIN", "にんじゃ": "NINJA", "しょうにん": "MERCHANT", "だいしょうにん": "TYCOON",
    "がくしゃ": "SCHOLAR", "かくとうけんし": "BRAWLER", "ほのおのけんし": "FIRE SWD", "かみなりとうし": "BOLTFIST",
    "しゅうどうそう": "MONK", "バジリスク": "BASILISK", "バグベア": "BUGBEAR", "ダークアイ": "DARK EYE",
    "ちょうきょうし": "TRAINER", "まものつかい": "TAMER", "ドラゴンナイト": "DRAGOON", "しにがみ": "REAPER",
    "あそびにん": "IDLER", "ギャンブラー": "GAMBLER", "やくしゃ": "ACTOR", "てじなし": "JUGGLER",
    "さすらいけんし": "WANDERER", "りょうりにん": "CHEF", "りょうし": "FISHER", "かじや": "SMITH",
    "えかき": "ARTIST", "おうじさま": "PRINCE", "クレス": "CLESS", "クラース": "KLARTH", "チェスター": "CHESTER",
    "モリスン": "MORRISON", "ダオス": "DHAOS", "パックマン": "PACMAN", "グロブダー": "GROBDA", "ピノ": "PINO",
    "クロービス": "CLOVIS", "かげきよ": "KAGEKIYO", "サンドラ": "SANDRA", "へいはち": "HEIHACHI",
    "バキュラ": "BACURA", "ギル": "GIL", "まんがか": "MANGAKA", "にんじゃがしら": "HEAD NIN", "たかのしん": "TAKANO",
    "プリーステス": "PRIEST", "シューター": "SHOOTER", "スナイパー": "SNIPER", "しっぷうけんし": "GALE SWD",
    "せいなるけんし": "HOLY SWD", "けんじゃ": "SAGE", "かに": "CRAB", "おどりこ": "DANCER", "モデル": "MODEL",
    "うたひめ": "DIVA", "めがみけんし": "GODDESS", "うらないし": "ORACLE", "ふうすいし": "GEOMANT",
    "おひめさま": "PRINCESS", "ミント": "MINT", "アーチェ": "ARCHE", "すず": "SUZU", "アチャ": "ACHA",
    "ワルキューレ": "VALKYRIE", "モモ": "MOMO", "ワンダーモモ": "W. MOMO", "ながせれいこ": "NAGASE", "カイ": "KAI",
    "ソーサリス": "SORCRESS", "ウィッチ": "WITCH", "ギャル": "GAL", "のいちご": "NOICHIGO",
}

# (label, bank, [(table file offset, first index, count)], [string pools: file start, end])
# A pool is exactly the run of strings its own table addresses; end = the byte after the last terminator.
TABLES = (
    ("change menu", 9, [(0x25354, 1, 88)]),
    ("form names", 3, [(0xC18C, 0, 67), (0xC3A0, 0, 67)]),
)
LIST_TABLE = 0x27B00                    # repoints.item_list_rewrites' copy of 0x25354, used by the eight-cell lists
EXTRA_POOL = {9: (0x279A0, 0x27AE0)}    # the unused end of repoints.py's bank-9 region


def _string(data, bank, table, index):
    at = table + 2 * index
    pointer = int.from_bytes(data[at:at + 2], "little")
    if not 0x4000 <= pointer < 0x8000:
        raise ValueError(f"{table:#X}[{index}] is not a pointer")
    start = bank * 0x4000 + pointer - 0x4000
    return start, data.index(0, start)


def string_addresses(dump):
    """File offsets of every Japanese name string this step replaces."""
    return {_string(dump, bank, table, i)[0]
            for _label, bank, tables in TABLES for table, first, count in tables
            for i in range(first, first + count)}


def plan(dump, names=NAMES, cells=CELLS):
    """[(file offset, bytes)] for every pool and table, from the untouched dump. `cells` None: the caller measures."""
    writes = []
    for label, bank, tables in TABLES:
        sites, pools = [], []
        for table, first, count in tables:
            spans = [_string(dump, bank, table, i) for i in range(first, first + count)]
            if any(a[1] + 1 != b[0] for a, b in zip(spans, spans[1:])):
                raise ValueError(f"{label}: strings of {table:#X} are not contiguous")
            pools.append((spans[0][0], spans[-1][1] + 1))
            for i, (start, end) in enumerate(spans, first):
                japanese = charmap_solved.decode(dump[start:end], 0).replace(ICON, "").strip()
                sites.append((table + 2 * i, names[japanese]))
                if bank == 9:
                    sites.append((LIST_TABLE + 2 * i, names[japanese]))
        if bank in EXTRA_POOL:
            pools.append(EXTRA_POOL[bank])
        # Longest first, each into the first pool that still has room; shared names are stored once.
        room = [[start, end, bytearray()] for start, end in pools]
        where = {}
        for name in sorted({name for _, name in sites}, key=lambda n: (-len(n), n)):
            if cells and len(name) > cells:
                raise ValueError(f"{name!r} is wider than {cells} cells")
            raw = insert.encode(name) + b"\0"
            for start, end, data in room:
                if start + len(data) + len(raw) <= end:
                    where[name] = start + len(data)
                    data += raw
                    break
            else:
                raise ValueError(f"{label}: no room for {name!r}")
        writes += [(start, bytes(data.ljust(end - start, b"\0"))) for start, end, data in room]
        writes += [(at, (where[name] - bank * 0x4000 + 0x4000).to_bytes(2, "little")) for at, name in sites]
    return writes


def apply(image, dump):
    start, end = EXTRA_POOL[9]
    if any(image[start:end]):
        raise ValueError("bank 9's spare pool is in use - repoints.py grew into it")
    for at, data in plan(dump):
        image[at:at + len(data)] = data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    dump = insert.ROM.read_bytes()
    count = len(plan(dump))
    if not args.check:
        image = bytearray(BUILD.read_bytes())
        apply(image, dump)
        BUILD.write_bytes(bytes(image))
    print(f"costume names: {len(NAMES)} names, {count} writes {'planned' if args.check else 'applied'}")


if __name__ == "__main__":
    main()
