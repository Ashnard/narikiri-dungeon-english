"""review_batch.py: export a translation-accuracy batch for a reviewer.

`wrap_batch.py` fixes layout; this is for meaning. It exports address + Japanese + current English so a reviewer can
judge the translation itself, which is where the real defects have been found before (three mistranslations came out of
a read-through: "WONDER TYPHOON!" for a line about men being delighted, "PRINCE..." for "a sturdy girl", and "TEMPER"
for "skills in moderation").

Batches are ordered by bank so a reviewer sees related strings together and terminology stays consistent.

    python -X utf8 tools/review_batch.py --bank 3 --limit 120 --tag r03a
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402
import nd  # noqa: E402

OUT = ROOT / "work" / "tl"
JP_ROM = ROOT.parent / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=int, required=True)
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--tag", required=True)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    data = nd.ROM.read_bytes()
    jp = JP_ROM.read_bytes()
    lo = args.bank * 0x4000
    hi = lo + 0x4000

    rows = []
    for _, _, addr, _, en in ins.load_translations():
        if not lo <= addr < hi:
            continue
        end = data.find(b"\x00", addr)
        slot = end - addr
        japanese = cs.decode(jp, addr, min(slot, 64)).replace("\t", " ")
        rows.append((addr, slot, en, japanese))
    rows.sort()
    rows = rows[: args.limit]

    path = OUT / f"{args.tag}.tsv"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("ADDR\tSLOT\tCURRENT_EN\tJAPANESE\n")
        for addr, slot, en, japanese in rows:
            fh.write(f"{addr:06X}\t{slot}\t{en}\t{japanese}\n")
    print(f"wrote {path}: {len(rows)} string(s) from bank {args.bank}")


if __name__ == "__main__":
    main()
