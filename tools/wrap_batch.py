"""wrap_batch.py: export the mid-word wraps as a translator batch, so they can be fixed in bulk.

The remaining wraps are not a padding problem - `fix_wraps.py` already pads every page that has room. They are a wording
problem: 604 of them have a space inside the first 16 glyphs but a slot that is already full, so the only fix is to say
the same thing in a way that lands the break on a word, within the same byte budget.

That is a translation task, so it goes through the usual batch pipeline: this writes a TSV, agents rewrite the English,
and `wrap_apply.py` validates the result before merging.

    python -X utf8 tools/wrap_batch.py --limit 120 --tag w01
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
import page_check as pc  # noqa: E402

OUT = ROOT / "work" / "tl"
JP_ROM = ROOT.parent / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--tag", required=True)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    data = nd.ROM.read_bytes()
    jp = JP_ROM.read_bytes()

    rows = []
    for _, _, addr, _, en in ins.load_translations():
        pages = en.split("|")
        # Every LINE boundary counts: a page over 2*LINE glyphs scrolls and its third line starts at 2*LINE.
        # This was hardcoded to 16 for several rounds after page_check.LINE moved to 18, which made every exported
        # batch full of rows that were already clean at 18 and hid the rows that genuinely break - three separate
        # agents spotted it. Read the constant, never repeat it.
        wraps_any = any(
            pc.glyph_at(p, b - 1) not in (" ", "")
            for p in pages
            for b in range(pc.LINE, pc.glyphs(p), pc.LINE)
        )
        if not wraps_any:
            continue
        end = data.find(b"\x00", addr)
        slot = end - addr
        used = len(ins.encode(en))
        japanese = cs.decode(jp, addr, min(slot, 60)).replace("\t", " ")
        rows.append((slot - used, addr, slot, used, len(pages), en, japanese))

    # full slots first: those are the ones padding cannot fix
    rows.sort(key=lambda r: (r[0], r[1]))
    rows = rows[: args.limit]

    path = OUT / f"{args.tag}.tsv"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("ADDR\tSLOT\tPAGES\tUSED\tSPARE\tCURRENT_EN\tJAPANESE\n")
        for spare, addr, slot, used, npages, en, japanese in rows:
            fh.write(f"{addr:06X}\t{slot}\t{npages}\t{used}\t{spare}\t{en}\t{japanese}\n")
    print(f"wrote {path}: {len(rows)} string(s)")
    print(f"  {sum(1 for r in rows if r[0] == 0)} with a completely full slot")


if __name__ == "__main__":
    main()
