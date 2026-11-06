"""fix_wraps.py: pad pages so the 16-character line break lands on a word boundary.

The engine wraps mid-word, so "AND FOUND A DAZZLING LIGHT." renders as "AND FOUND A DAZZ" / "LING LIGHT." - ugly, and
the one thing the byte-level checks cannot see. The fix is to pad line 1 out to 16 characters with spaces, which pushes
the whole word to line 2.

Padding GROWS the string, so a page is only rewritten when the slot has room for the extra bytes. Pages with no slack
keep their mid-word break; that is a slot limitation, not an oversight.

    python -X utf8 tools/fix_wraps.py --dry-run     # report what would change
    python -X utf8 tools/fix_wraps.py
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402
import page_check as pc  # noqa: E402

TOKEN = re.compile(r"\{[0-9A-Fa-f]+\}")


LINE = pc.LINE           # the ROM's wrap column, patched to 18 in tools/build.py


def glyphs(page):
    return len(TOKEN.sub("x", page))


def pad_page(page):
    """Insert spaces so glyph LINE is a space. Returns the padded page, or None if impossible."""
    if glyphs(page) <= LINE or pc.glyph_at(page, LINE - 1) == " ":
        return None
    # find the last space before the wrap point, in GLYPH space; tokens are single glyphs so index carefully
    cut = None
    seen = 0
    i = 0
    while i < len(page) and seen < LINE:
        m = TOKEN.match(page, i)
        if m:
            seen += 1
            if seen == LINE:
                break
            i = m.end()
            continue
        if page[i] == " ":
            cut = i
        seen += 1
        i += 1
    if cut is None:
        return None
    # replace that single space with enough spaces to reach the LINE-glyph boundary
    need = LINE - glyphs(page[:cut])
    if need <= 0:
        return None
    return page[:cut] + " " * (1 + need) + page[cut + 1:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    data = ins.ROM.read_bytes()
    fixed = skipped = 0
    for path in (ins.MANUAL, ins.TRANSLATIONS):
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        out = []
        for line in lines:
            if not line.strip() or line.lstrip().startswith("#"):
                out.append(line)
                continue
            parts = line.split("\t")
            try:
                addr = int(parts[0], 16)
            except ValueError:
                out.append(line)
                continue
            en = "\t".join(parts[1:])
            end = data.find(b"\x00", addr)
            slot = end - addr
            pages = en.split("|")
            changed = False
            for n, page in enumerate(pages):
                padded = pad_page(page)
                if padded is None:
                    continue
                candidate = "|".join(pages[:n] + [padded] + pages[n + 1:])
                if len(ins.encode(candidate)) <= slot:
                    pages[n] = padded
                    changed = True
            if changed:
                fixed += 1
                out.append(parts[0] + "\t" + "|".join(pages))
            else:
                if any(pad_page(p) is not None for p in pages):
                    skipped += 1
                out.append(line)
        if not args.dry_run and fixed:
            path.write_text("\n".join(out) + "\n", encoding="utf-8")
    verb = "would fix" if args.dry_run else "fixed"
    print(f"{verb} {fixed} string(s); {skipped} still wrap mid-word because their slot has no room")


if __name__ == "__main__":
    main()
