"""reflow_manual.py: pad manual.txt rows to the engine's 16-column wrap so pages break between words.

The engine wraps at 16 glyphs without looking at word boundaries, so a line longer than that splits a word. The project's
rule is therefore: content stops at 15 columns and line 1 of a page is padded to exactly 16, which forces the break to
fall where the author intended. The bank 27/28 batch was written without that padding, and page_check reported 183 pages
breaking mid-word.

This rewrites ONLY the rows of the given banks, leaving every other byte of manual.txt untouched, and is idempotent: a
second run makes no changes. The token forms ({04D9}, {03D9}, ...) count as one column, matching page_check.

    python -X utf8 tools/research/reflow_manual.py --banks 27 28 [--dry-run]
"""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import page_check  # noqa: E402

MANUAL = ROOT / "script" / "manual.txt"
LINE = 16
MAX_COLS = LINE - 1          # content stops at 15


def tokens(text):
    """Split into (token, width) using page_check's definition: a {..} token is one column."""
    out = []
    i = 0
    while i < len(text):
        m = page_check.TOKEN.match(text, i)
        if m:
            out.append((m.group(0), 1))
            i = m.end()
        else:
            out.append((text[i], 1))
            i += 1
    return out


def glyphs_of(text):
    """Column width of a fragment, counting a {..} token as one column (same rule as page_check)."""
    return sum(width for _t, width in tokens(text))


def reflow_page(page):
    """Reflow one page.

    A page that already fits in 16 columns is left exactly as written - "GOT ARCANA CARD." is a clean single line even
    though it has 16 glyphs, and wrapping it at 15 would split it. Only a page longer than one line is word-wrapped, and
    then every line except the last is padded to 16 so the engine's break lands on a space.

    Runs of spaces are collapsed first, so the function recovers text a previous over-eager pass padded.
    """
    page = re.sub(" +", " ", page)
    if page_check.glyphs(page) <= LINE:
        return page

    words = page.split(" ")
    lines = []
    cur = []
    cur_w = 0
    for idx, word in enumerate(words):
        w = sum(width for _t, width in tokens(word))
        need = w if not cur else cur_w + 1 + w
        too_long = need > MAX_COLS
        # The FINAL line of a page may use the full 16 columns: nothing follows it, so there is no break to protect.
        # Without this, "... TRAINED IN WATER" (exactly 16) is split into "TRAINED IN" + "WATER", which costs a whole
        # padded line and overflows slots that currently fit.
        rest = " ".join(words[idx:])
        last_chance = glyphs_of(rest) <= LINE
        if too_long and cur and not last_chance:
            lines.append(cur)
            cur = [word]
            cur_w = w
        else:
            cur.append(word)
            cur_w = need
    if cur:
        lines.append(cur)

    rendered = []
    for idx, parts in enumerate(lines):
        text = " ".join(parts)
        if idx < len(lines) - 1:
            text = text + " " * (LINE - page_check.glyphs(text))
        rendered.append(text)
    return "".join(rendered)


def reflow_row(text):
    return "|".join(reflow_page(p) for p in text.split("|"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--banks", type=int, nargs="+", default=[27, 28])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    lines = MANUAL.read_text(encoding="utf-8").splitlines()
    changed = 0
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
        if addr // 0x4000 not in args.banks:
            out.append(line)
            continue
        new = reflow_row(text)
        if new != text:
            changed += 1
        out.append(f"{head}\t{new}")

    print(f"rows reflowed: {changed}")
    if args.dry_run:
        return
    MANUAL.write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
