"""reflow_controls.py: give every page the explicit line break it needs at the new line width.

The VWF measures a line in pixels - 16 cells of 8 px - and holds about 30 characters, but the engine does not
word-wrap: whatever glyph is in the next cell after 128 px is pushed to the next line, even mid-word. The corpus was
authored for the old 16-glyph grid, so a page whose *new* 128 px break lands inside a word draws as
`BREAKS INSIDE A WOR / D` (`tools/page_check.py` lists them).

This replaces the space at the last word boundary before such a break with the engine's own line-break control
(`{01}`), so the word starts the next line. The substitution is **length-neutral**: one space (one encoded byte) becomes
one control byte, so no translation slot changes size. Pages with no word boundary before the break cannot be fixed
this way and are reported for a wording pass.

Run after the translation is final and before tools/build.py.

    python -X utf8 tools/reflow_controls.py --dry-run
    python -X utf8 tools/reflow_controls.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import form_descriptions as fd  # noqa: E402
import insert as ins            # noqa: E402
import page_check as pc         # noqa: E402


def fix_page(page: str) -> str | None:
    """The page with `{01}` at the word boundaries its 128 px breaks fall inside, or None if that cannot be done."""
    for _ in range(16):
        if not pc.splits(page):
            return page
        u, lines, kinds = pc.layout(page)
        target = None
        for i, kind in enumerate(kinds):
            if kind != "auto":
                continue
            line, nxt = lines[i], lines[i + 1]
            if not line or not nxt:
                continue
            before, after = u[line[-1]], u[nxt[0]]
            if before[2] or after[2]:
                continue
            if before[0] != " " and after[0] != " ":
                for k in reversed(line):
                    if u[k][0] == " " and k != line[0]:      # never break at a line's own indent
                        target = k
                        break
                break
        if target is None:
            return None
        u[target] = (pc.LINE_BREAK, 0, True)
        page = "".join(text for text, _px, _tok in u)
    return None if pc.splits(page) else page


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    dump = ins.ROM.read_bytes()
    keep = {row[2] for row in ins.load_translations()}
    descriptions = {off for _table_at, off in fd.entries(dump)}
    manual = {row[2] for row in ins._read_table(ins.MANUAL, "manual.txt")} if ins.MANUAL.is_file() else set()

    total_fixed = total_unfixable = 0
    for path in (ins.TRANSLATIONS, ins.MANUAL):
        if not path.is_file():
            continue
        out = []
        fixed = unfixable = 0
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                out.append(line)
                continue
            parts = line.split("\t")
            try:
                addr = int(parts[0].strip(), 16)
            except ValueError:
                out.append(line)
                continue
            en = "\t".join(parts[1:])
            effective = addr in keep and addr not in descriptions and (
                (path is ins.MANUAL and addr in manual) or (path is ins.TRANSLATIONS and addr not in manual))
            if not effective:
                out.append(line)
                continue
            pages = en.split("|")
            new_pages = []
            changed = False
            for page in pages:
                if pc.splits(page):
                    fixed_page = fix_page(page)
                    if fixed_page is None:
                        unfixable += 1
                        print(f"  {addr:06X}  cannot fix at a word boundary: {page[:60]!r}")
                        new_pages.append(page)
                        continue
                    changed = True
                    new_pages.append(fixed_page)
                else:
                    new_pages.append(page)
            if not changed:
                out.append(line)
                continue
            candidate = "|".join(new_pages)
            if len(ins.encode(candidate)) != len(ins.encode(en)):
                raise SystemExit(f"{addr:06X}: the line-break substitution changed the encoded length - refusing")
            fixed += 1
            out.append(parts[0] + "\t" + candidate)
        if not args.dry_run and (fixed or unfixable):
            path.write_text("\n".join(out) + "\n", encoding="utf-8")
        verb = "would fix" if args.dry_run else "fixed"
        print(f"== {path.name}: {verb} {fixed} row(s), {unfixable} need wording")
        total_fixed += fixed
        total_unfixable += unfixable
    print(f"== {total_fixed} row(s) re-flowed, {total_unfixable} left for a wording pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
