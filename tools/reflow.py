"""reflow.py: re-derive each page's line padding by word-wrapping, instead of nudging existing spaces.

Padding was being done by finding "the last space before the wrap column" and widening it. That works one page at a
time but does not commute: once a page has been padded for one column width, re-padding it for another corrupts it,
because the widened space is what the next pass keys on. That is exactly what happened when the line width was
temporarily raised to 18 and then put back - the corpus was left with 186 wrapped pages instead of 39, and there was no
backup (translations.txt is untracked).

So this rebuilds the layout properly: collapse every run of spaces to one word separator, then greedily pack words into
lines of LINE glyphs, padding every line except the last to exactly LINE. A page whose reflow would not fit its slot is
left untouched.

    python -X utf8 tools/reflow.py --dry-run
    python -X utf8 tools/reflow.py
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert as ins  # noqa: E402
import nd  # noqa: E402
import page_check as pc  # noqa: E402

TOKEN = re.compile(r"\{[0-9A-Fa-f]+\}")
LINE = pc.LINE


def atoms(page):
    """Split a page into atoms: a token or a character. Spaces are separators."""
    out = []
    i = 0
    while i < len(page):
        m = TOKEN.match(page, i)
        if m:
            out.append(m.group(0))
            i = m.end()
            continue
        out.append(page[i])
        i += 1
    return out


def wrap_variants(page):
    """Two layouts: with a separating space on every line break, and without when the line is exactly LINE.

    A line of exactly LINE glyphs needs no padding - the engine breaks at the column regardless. Forcing a space there
    costs one byte per line, and that byte is what stops tight strings from fitting. So the padded form is preferred
    (it keeps the stored text readable and re-wrappable) and the bare form is the fallback for slots that cannot afford
    it. Both render identically.
    """
    if pc.glyphs(page) <= LINE:
        return []
    words = [w for w in re.split(r" +", page.strip()) if w]
    if not words:
        return []
    lines, cur = [], ""
    for word in words:
        candidate = word if not cur else cur + " " + word
        if pc.glyphs(candidate) <= LINE:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)

    def join(force_space):
        out = []
        for idx, line in enumerate(lines):
            if idx < len(lines) - 1:
                pad = LINE - pc.glyphs(line)
                out.append(line + " " * (max(1, pad) if force_space else pad))
            else:
                out.append(line)
        return "".join(out)

    return [join(True), join(False)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    data = nd.ROM.read_bytes()
    changed = fixed = skipped = 0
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
            pages = en.split("|")
            end = data.find(b"\x00", addr)
            slot = end - addr
            new_pages, touched = [], False
            for page in pages:
                wrapped = pc.wrap_page(page)
                if wrapped != page:
                    touched = True
                new_pages.append(wrapped)
            if not touched:
                out.append(line)
                continue
            candidate = "|".join(new_pages)
            try:
                fits = len(ins.encode(candidate)) <= slot
            except ins.InsertError:
                fits = False
            if not fits:
                skipped += 1
                out.append(line)
                continue
            changed += 1
            if not any(pc.glyphs(p) > LINE and pc.glyph_at(p, LINE - 1) not in (" ", "")
                       for p in new_pages):
                fixed += 1
            out.append(parts[0] + "\t" + candidate)
        if not args.dry_run and changed:
            path.write_text("\n".join(out) + "\n", encoding="utf-8")
    verb = "would reflow" if args.dry_run else "reflowed"
    print(f"{verb} {changed} string(s) ({fixed} now break on a word); {skipped} skipped for slot space")


if __name__ == "__main__":
    main()
