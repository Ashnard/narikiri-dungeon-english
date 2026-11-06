"""apply_wraps.py: reflow the rows that wrap mid-word, but only when the padded text still fits the slot.

Padding a line to 16 columns adds bytes, so a blanket reflow would overflow some slots. This reflows every row whose pages
break mid-word, checks each against its slot, and writes back only the ones that still fit - then reports the ones that
need their wording shortened by hand.

It rewrites BOTH tables (translations.txt and manual.txt) because the offending rows live in both; every other line is
preserved byte for byte.

    python -X utf8 tools/research/apply_wraps.py --dry-run
    python -X utf8 tools/research/apply_wraps.py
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

TABLES = (ROOT / "script" / "translations.txt", ROOT / "script" / "manual.txt")


def needs_reflow(text):
    return any(page_check.glyphs(p) > rf.LINE for p in text.split("|"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    data = insert.ROM.read_bytes()
    changed = 0
    skipped = []

    for path in TABLES:
        lines = path.read_text(encoding="utf-8").splitlines()
        out = []
        for line in lines:
            if line.startswith("#") or "\t" not in line:
                out.append(line)
                continue
            head, text = line.split("\t", 1)
            try:
                addr = int(head, 16)
            except ValueError:
                out.append(line)
                continue
            if not needs_reflow(text):
                out.append(line)
                continue
            new = rf.reflow_row(text)
            if new == text:
                out.append(line)
                continue
            _raw, slot = insert.string_at(data, addr)
            try:
                new_len = len(insert.encode(new))
            except Exception as exc:
                skipped.append((addr, f"encode error: {exc}"))
                out.append(line)
                continue
            if new_len > slot:
                skipped.append((addr, f"reflow {new_len} > slot {slot}"))
                out.append(line)
                continue
            out.append(f"{head}\t{new}")
            changed += 1
        if not args.dry_run:
            path.write_text("\n".join(out) + "\n", encoding="utf-8")

    print(f"rows reflowed: {changed}{' (dry run)' if args.dry_run else ''}")
    print(f"rows left alone because the padded text does not fit: {len(skipped)}")
    for addr, why in skipped[:15]:
        print(f"  {addr:#08X}  {why}")


if __name__ == "__main__":
    main()
