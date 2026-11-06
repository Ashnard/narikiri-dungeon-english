"""real_wrap_check.py: flag only the page breaks the engine can actually cut a word on.

page_check's `wrap_page` applies its "content must stop at 15 columns" rule to every line, including the last line of a
page. That is right for a page that continues onto another line, but a page's LAST line cannot cut anything: the page ends
there. Treating it as a defect makes the tool demand a longer canonical form (an extra padded line), which then overflows
slots that render perfectly well - that is the source of the 55 rows `apply_wraps` reports as "would not fit".

This implements what the hardware does: chop the page into 16-column lines and complain only when a line that is NOT the
last one ends without a space, i.e. the break falls inside a word.

    python -X utf8 tools/research/real_wrap_check.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import insert  # noqa: E402
import page_check  # noqa: E402


def page_defects(page):
    """Column indexes where a non-final line ends mid-word."""
    lines = page_check.lines_of(page)
    bad = []
    for idx, line in enumerate(lines[:-1]):
        if not line.endswith(" "):
            bad.append(idx)
    return bad


def main():
    rows = insert.load_translations()
    flagged = []
    for name, lineno, addr, _jp, en in rows:
        for pageno, page in enumerate(en.split("|"), 1):
            if page_defects(page):
                flagged.append((addr, pageno, name, lineno, page))

    print(f"rows with a REAL mid-word break (non-final line): {len(flagged)}")
    for addr, pageno, name, lineno, page in flagged[:25]:
        print(f"  {addr:#08X} page {pageno} ({name}:{lineno})")
        for line in page_check.lines_of(page):
            print(f"      {line!r}")


if __name__ == "__main__":
    main()
