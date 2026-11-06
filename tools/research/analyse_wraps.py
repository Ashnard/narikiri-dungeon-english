"""analyse_wraps.py: how many rows wrap mid-word, and would a canonical reflow still fit their slots?

page_check reports 140 pages that break mid-word in the older corpus. Padding a line to 16 columns adds bytes, so a reflow
can overflow a slot that currently fits. This measures both before anything is written: for every row whose page breaks
mid-word, compare the current encoding length with the reflowed one against the slot.

    python -X utf8 tools/research/analyse_wraps.py [--limit 20]
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import insert  # noqa: E402
import page_check  # noqa: E402
import reflow_manual as rf  # noqa: E402


def bad_rows(rows, data):
    """Rows whose pages are not canonically wrapped, with slot info."""
    out = []
    for name, lineno, addr, _jp, en in rows:
        pages = en.split("|")
        if not any(page_check.glyphs(p) > rf.LINE for p in pages):
            continue
        new = rf.reflow_row(en)
        if new == en:
            continue
        _raw, slot = insert.string_at(data, addr)
        try:
            cur_len = len(insert.encode(en))
            new_len = len(insert.encode(new))
        except Exception:
            continue
        out.append((addr, slot, cur_len, new_len, name, lineno, en, new))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=20)
    args = ap.parse_args()

    data = insert.ROM.read_bytes()
    rows = insert.load_translations()
    bad = bad_rows(rows, data)

    fit = [b for b in bad if b[3] <= b[1]]
    over = [b for b in bad if b[3] > b[1]]
    print(f"rows that wrap mid-word: {len(bad)}")
    print(f"  reflow fits the slot : {len(fit)}")
    print(f"  reflow would overflow: {len(over)}")

    for addr, slot, cur, new, name, lineno, en, _new in over[:args.limit]:
        print(f"  OVER {addr:#08X} slot {slot:3d} now {cur:3d} reflowed {new:3d} ({name}:{lineno})")
        print(f"       {en[:70]!r}")


if __name__ == "__main__":
    main()
