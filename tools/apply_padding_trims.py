"""apply_padding_trims.py: apply approved trim candidates from the unpadded-page audit.

`tools/research/wrap_padding_audit.py` proposes, for each page that is readable but not canonically padded, the cheapest
wording change that would make it canonical and fit its slot. This applies the ones a reviewer approved, and refuses
anything that would not still be canonical or would overflow the slot - the candidate is re-derived here rather than
trusted from a file, so a stale audit cannot write bad text.

    python -X utf8 tools/apply_padding_trims.py 0640AD 0887AD ...    # apply
    python -X utf8 tools/apply_padding_trims.py --dry-run 0640AD     # show what would change
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert as ins  # noqa: E402
import page_check as pc  # noqa: E402
import wrap_padding_audit as audit  # noqa: E402


def rows_by_addr():
    """addr -> its unpadded pages, in page order.

    A row can have more than one unpadded page, and the audit lists each of them separately. The approved list therefore
    carries an address once per page approved - that is why some appear twice - so the count of occurrences is the
    number of pages to fix.
    """
    out = {}
    for r in audit.collect():
        out.setdefault(r["addr"], []).append(r)
    return out


def replace_row(path, addr, new_en):
    """Replace the English of one row, keeping comments and every other line byte-identical."""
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
    ap.add_argument("addresses", nargs="+")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    wanted = []
    for a in args.addresses:
        addr = int(a, 16)
        wanted.append(addr)

    data = audit.ROM.read_bytes()
    candidates = rows_by_addr()
    applied = skipped = 0
    # How many pages of each row were approved = how many times the address was listed.
    quota = {}
    for addr in wanted:
        quota[addr] = quota.get(addr, 0) + 1

    done = {}
    for addr, wanted_pages in quota.items():
        rows = candidates.get(addr)
        if not rows:
            print(f"{addr:06X}  REFUSED: not an unpadded page in the audit")
            skipped += 1
            continue
        if wanted_pages > len(rows):
            print(f"{addr:06X}  note: listed {wanted_pages}x but only {len(rows)} unpadded page(s); applying {len(rows)}")
        for r in rows[:wanted_pages]:
            if not r["trim"]:
                print(f"{addr:06X}  REFUSED: the audit found no trim for page {r['page']} that fits")
                skipped += 1
        todo = [r for r in rows[:wanted_pages] if r["trim"]]
        if not todo:
            continue
        en = ins.load_translations()
        _row = next((x for x in en if x[2] == addr), None)
        if _row is None:
            print(f"{addr:06X}  REFUSED: no translation row")
            skipped += 1
            continue
        pages = _row[4].split("|")
        bad = []
        # Apply every approved page of this row at once, then validate only the pages being changed - the row may have
        # other unpadded pages the reviewer deliberately left alone.
        for r in todo:
            pages[r["page"] - 1] = r["trim"]
        for r in todo:
            page = pages[r["page"] - 1]
            if pc.splits(page):
                bad.append(f"page {r['page']} breaks inside a word")
            if pc.wrap_page(page) != page:
                bad.append(f"page {r['page']} is not canonical")
        new_en = "|".join(pages)
        slot = data.find(b"\x00", addr) - addr
        try:
            size = len(ins.encode(new_en))
        except ins.InsertError as exc:
            bad.append(str(exc))
            size = None
        if size is not None and size > slot:
            bad.append(f"{size} bytes > slot {slot}")
        if bad:
            print(f"{addr:06X}  REFUSED: {'; '.join(bad)}")
            skipped += 1
            continue

        where = ""
        if not args.dry_run:
            for path in (ins.MANUAL, ins.TRANSLATIONS):
                if path.is_file() and replace_row(path, addr, new_en):
                    where = f" -> {path.name}"
                    break
            if not where:
                print(f"{addr:06X}  REFUSED: row not found in either file")
                skipped += 1
                continue
        for r in todo:
            print(f"{addr:06X}  p{r['page']} [{r['severity'] or 'none'}] {r['trim_kind']}{where}")
            print(f"           was: {r['text']!r}")
            print(f"           now: {r['trim']!r}")
            applied += 1
            done[addr] = done.get(addr, 0) + 1

    print(f"\n{'would apply' if args.dry_run else 'applied'} {applied}, skipped {skipped}")


if __name__ == "__main__":
    main()
