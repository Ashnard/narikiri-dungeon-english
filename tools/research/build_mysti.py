"""build_mysti.py: assemble the Madame Mysti speech (0x0928E7) and check it fits and wraps cleanly.

Rules that matter here:
  * the slot is 273 bytes and the original uses all of it, so the English must fit in 273 including the 0x02 separators;
  * the engine wraps after 16 glyphs, so a line is forced to break by padding line 1 to exactly 16 characters;
  * content per line should stop at 15 (a full 16th glyph leaves no room for the separator).

The output string is printed ready to paste into script/manual.txt.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import insert  # noqa: E402
import page_check  # noqa: E402

ADDR = 0x0928E7
SLOT = 273

# (line1, line2) per page, following the original's 11 pages.
PAGES = [
    ("SO YOU HAVE 22", "CARDS."),
    ("OH MY... THIS", "IS RUDE."),
    ("LET ME READ", "YOUR FUTURE."),
    ("......",),                     # a pause page: one line, no forced break, saves 16 bytes
    ("I CANNOT SEE", "PAST OR FUTURE."),
    ("YOU... WHO", "ARE YOU?"),
    ("......",),
    ("OH HO HO! TAKE", "CARDS BACK."),
    ("YES! YOU SHOWED", "ME THE ARCANA."),
    ("I MUST THANK", "YOU!"),
    ("TAKE MY", "TREASURE!"),
]


def build():
    out = []
    for i, lines in enumerate(PAGES):
        l1 = lines[0]
        l2 = lines[1] if len(lines) > 1 else None
        if len(l1) > 15 or (l2 and len(l2) > 15):
            print(f"  page {i+1}: line too long ({len(l1)}, {len(l2) if l2 else 0})")
        page = l1.ljust(16) + l2 if l2 else l1
        out.append(page)
    text = "|".join(out) + "|"
    return text


def main():
    text = build()
    enc = insert.encode(text)
    print(f"pages {len(PAGES)}, encoded {len(enc)} bytes (slot {SLOT})")
    print(f"fits: {'yes' if len(enc) <= SLOT else 'NO'}")

    # wrap check on the encoded form (page_check works on the decoded text)
    bad = 0
    decoded_pages = text.split("|")
    for i, page in enumerate(decoded_pages):
        if not page:
            continue
        cols = page_check.glyphs(page)
        if cols > page_check.LINE * 2:
            print(f"  page {i+1}: {cols} columns, more than two lines")
            bad += 1
    print(f"pages over two lines: {bad}")
    print()
    print("--- paste into script/manual.txt ---")
    print(f"{ADDR:06X}\t{text}")


if __name__ == "__main__":
    main()
