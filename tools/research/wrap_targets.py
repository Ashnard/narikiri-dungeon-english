"""wrap_targets.py: the mid-word wraps that rewording can fix, with the room each one has.

`fix_wraps.py` can only pad, so it skips a page whose slot is full. Many of those can still be fixed by wording the
line so a word boundary lands on character 16 - which needs the slot size to hand, not a guess.

Prints, for each remaining wrap, the address, slot, bytes used and the Japanese, ordered by how much room there is.

    python -X utf8 tools/research/wrap_targets.py --limit 30
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402
import nd  # noqa: E402

TOKEN = re.compile(r"\{[0-9A-Fa-f]+\}")


def glyphs(page):
    return len(TOKEN.sub("x", page))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=30)
    args = ap.parse_args()

    data = nd.ROM.read_bytes()
    rows = []
    for _, _, addr, _, en in ins.load_translations():
        pages = en.split("|")
        if not any(glyphs(p) > 16 and p[15:16] != " " for p in pages):
            continue
        end = data.find(b"\x00", addr)
        slot = end - addr
        used = len(ins.encode(en))
        rows.append((slot - used, addr, slot, used, en, cs.decode(data, addr, min(slot, 40))))

    rows.sort(reverse=True)
    print(f"{len(rows)} string(s) wrap mid-word; showing {min(args.limit, len(rows))} with the most spare room\n")
    for slack, addr, slot, used, en, jp in rows[:args.limit]:
        bad = [p for p in en.split("|") if glyphs(p) > 16 and p[15:16] != " "]
        print(f"{addr:06X} slot={slot:3d} used={used:3d} spare={slack:2d}")
        print(f"    JP {jp}")
        for p in bad:
            print(f"    wraps: {p[:16]!r} / {p[16:]!r}")


if __name__ == "__main__":
    main()
