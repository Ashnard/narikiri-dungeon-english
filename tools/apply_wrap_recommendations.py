"""apply_wrap_recommendations.py: apply the reviewed recommendations from the wrap review.

`tools/research/wrap_review_export.py` decides, per open page, between padding only, a mechanical punctuation/filler
trim, a hand-written rewrite, and leaving it alone - and it only offers an option whose fit it has already checked
against the ROM. This applies every option except `leave`.

    python -X utf8 tools/apply_wrap_recommendations.py --dry-run
    python -X utf8 tools/apply_wrap_recommendations.py
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert as ins  # noqa: E402
import page_check as pc  # noqa: E402
import wrap_review_export as review  # noqa: E402


def replace_row(path, addr, new_en):
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("#") or "\t" not in line:
            continue
        head = line.split("\t")[0].strip()
        try:
            if int(head, 16) != addr:
                continue
        except ValueError:
            continue
        lines[i] = f"{head}\t{new_en}"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    dump = review.dump
    todo = {}
    for r in review.audit.collect():
        kind, text, why = review.suggest_for(r)
        if kind == "leave" or not text:
            continue
        todo.setdefault(r["addr"], []).append((r, kind, text, why))

    applied = refused = 0
    for addr, items in todo.items():
        row = next((x for x in ins.load_translations() if x[2] == addr), None)
        if row is None:
            print(f"{addr:06X}  REFUSED: no translation row")
            refused += 1
            continue
        pages = row[4].split("|")
        slot = dump.find(b"\x00", addr) - addr
        # A row can have several recommended pages, and padding each one individually can still overflow the slot in
        # total (091423: three pages that each fit alone). Accept pages in order while the row stays inside the slot,
        # and say which ones were dropped rather than silently shipping a shorter list.
        kept, dropped = [], []
        for r, kind, text, _why in items:
            trial = list(pages)
            trial[r["page"] - 1] = text
            try:
                size = len(ins.encode("|".join(trial)))
            except ins.InsertError:
                size = None
            if size is not None and size <= slot:
                pages = trial
                kept.append((r, kind, text, _why))
            else:
                dropped.append((r, kind, text))
        problems = []
        for r, kind, text, _why in kept:
            page = pages[r["page"] - 1]
            if pc.splits(page):
                problems.append(f"page {r['page']} splits")
            if pc.wrap_page(page) != page:
                problems.append(f"page {r['page']} not canonical")
        new_en = "|".join(pages)
        try:
            size = len(ins.encode(new_en))
        except ins.InsertError as exc:
            problems.append(str(exc)[:60])
            size = None
        if size is not None and size > slot:
            problems.append(f"{size}B > slot {slot}B")
        if problems:
            print(f"{addr:06X}  REFUSED: {'; '.join(problems)}")
            refused += 1
            continue
        if not kept:
            continue

        where = ""
        if not args.dry_run:
            for path in (ins.MANUAL, ins.TRANSLATIONS):
                if path.is_file() and replace_row(path, addr, new_en):
                    where = f" -> {path.name}"
                    break
            if not where:
                print(f"{addr:06X}  REFUSED: row not found in either file")
                refused += 1
                continue
        for r, kind, text, _why in kept:
            print(f"{addr:06X} p{r['page']:<3} [{kind}]{where}")
            print(f"    was: {r['text']!r}")
            print(f"    now: {text!r}")
            applied += 1
        for r, kind, text in dropped:
            print(f"{addr:06X} p{r['page']:<3} [{kind}] DROPPED: the row would exceed its slot once the other pages "
                  f"are padded; needs a whole-row re-flow instead")
        print(f"    row {size}/{slot}B")

    print(f"\n{'would apply' if args.dry_run else 'applied'} {applied} page(s) across {len(todo)} row(s); "
          f"refused {refused}")


if __name__ == "__main__":
    main()
