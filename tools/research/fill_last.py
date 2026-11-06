"""fill_last.py: size-check the remaining translations before writing them.

Each candidate is encoded and compared with its slot; anything that does not fit is reported rather than written, because
an overlong line would be rejected by the inserter anyway and a silently truncated one would be a bug.

    python -X utf8 tools/research/fill_last.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import insert  # noqa: E402
import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"

CANDIDATES = [
    (0x00C426, "ACTOR"),
    (0x00C5E0, "PEN{04DB}"),
    (0x00E4B4, "1 DASH AND PUNCH!"),
    (0x00E863, "PBDAY"),
    (0x00F8BF, "WANTS SEE."),
    (0x00F931, "USE MOVE"),
    (0x00F96D, "POWER MOVES, NO COST SPARED."),
    (0x014666, "SHY"),
    (0x014715, "SHY"),
    (0x064696, "GOT ARCANA CARD.|2: THE PRIEST|"),
    (0x064FDB, "GOT ARCANA CARD.|5: THE POPE|"),
    (0x065C45, "GOT ARCANA CARD.|12: THE HANGED MAN|"),
    (0x066481, "GOT ARCANA CARD.|13: DEATH|"),
    (0x067013, "GOT ARCANA CARD.|17: THE STAR|"),
    (0x07B0B4, "GOT ARCANA CARD.|1: THE MAGICIAN|"),
]


def main():
    data = ROM.read_bytes()
    print(f"{'addr':>9} {'slot':>4} {'used':>4}  fits  japanese")
    bad = []
    for addr, text in CANDIDATES:
        raw, length = insert.string_at(data, addr)
        enc = insert.encode(text)
        ok = len(enc) <= length
        if not ok:
            bad.append((addr, length, len(enc)))
        print(f"{addr:#09X} {length:4d} {len(enc):4d}  {'yes' if ok else 'NO ':4}  {pc.decode(raw, 0)[:40]!r}")
        # wrap sanity: every page must be at most two 16 columns lines
        for i, page in enumerate(text.split("|")):
            if len(page) > 32:
                print(f"    page {i+1} is {len(page)} columns - more than two lines")
    if bad:
        print("\nDOES NOT FIT:", bad)
    else:
        print("\nall candidates fit")


if __name__ == "__main__":
    main()
