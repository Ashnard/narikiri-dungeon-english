"""classic_layout.py: lay flowing English out for the classic 8x8 box.

The classic box is two lines of 16 glyphs and the engine breaks *after* the 16th glyph, so a page's 16th glyph must be
a space (or a word that ends exactly there). The corpus stores those spaces literally, which is why making a line one
character shorter (a renamed character, say) can push the wrap into the middle of a word.

This turns flowing words into that form: word-wrap at 16, pad each line to 16 with spaces, keep the `|` page breaks
the caller supplies. It is the classic-side counterpart of the retired padding scripts, rewritten against the current
page_check rule rather than the old 12-glyph assumption, and it refuses to emit a page that would break a word.

    python -X utf8 tools/classic_layout.py --pages "THIS IS VALHALLA A POOR VILLAGE.|THE EXILED LIVE HERE."
    python -X utf8 tools/classic_layout.py --selftest
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import page_check as pc  # noqa: E402

LINE = 16
WRAP = LINE - 1   # a line must not end exactly at 16: the guard needs a space at the boundary


def layout_page(page: str) -> str:
    """Lay one page out as two 16-glyph lines, padded the way the corpus is.

    The split is chosen to balance the two lines (the corpus reads better than a greedy left fill), then each line is
    padded to 16 by widening its *last* word gap - the style the existing rows use, e.g. `THIS IS EUCLID  VILLAGE.`.
    """
    words = page.split()
    for word in words:
        if len(word) > WRAP:
            raise SystemExit(f"word longer than a line: {word!r}")

    # A page that fits on one line never wraps, so it needs no padding at all - padding it would waste slot bytes.
    if len(" ".join(words)) <= LINE:
        return " ".join(words)

    best = None
    for cut in range(1, len(words)):
        first, second = " ".join(words[:cut]), " ".join(words[cut:])
        if len(first) <= WRAP and len(second) <= WRAP:
            score = abs(len(first) - len(second))
            if best is None or score < best[0]:
                best = (score, first, second)
    if best is None:
        # Some rows are longer than the box on purpose: their page scrolls, and the corpus keeps them. Wrap greedily
        # into as many lines as the words need, padding every line but the last, so the 16-glyph boundary still lands
        # on a space - the engine scrolls, but it never cuts a word.
        lines, cur = [], ""
        for word in words:
            trial = word if not cur else f"{cur} {word}"
            if len(trial) <= WRAP:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        out = "".join(line.ljust(LINE) for line in lines[:-1]) + lines[-1]
        if pc.splits(out):
            raise SystemExit(f"laid-out page still breaks inside a word: {out!r}")
        return out
    _score, first, second = best

    def pad(line: str) -> str:
        # The pad goes *after* the last word: a line that ends on a letter would put the 16-glyph wrap inside it.
        # Only the first line needs it - the second ends the page, so trailing spaces there would waste slot bytes.
        return line.ljust(LINE)

    out = pad(first) + second
    if pc.splits(out):
        raise SystemExit(f"laid-out page still breaks inside a word: {out!r}")
    return out


def layout_row(en: str) -> str:
    return "|".join(layout_page(p) for p in en.split("|"))


def selftest() -> int:
    cases = [
        ("THIS IS VALHALLA.", True),
        ("THE EXILED LIVE HERE.", True),
        ("POVERTY AND WAR.", True),
    ]
    for text, _ok in cases:
        out = layout_row(text)
        assert not pc.splits(out.split("|")[0]), (text, out)
        print(f"  {text!r} -> {out!r}")
    print("selftest ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", help="flowing English with | page breaks")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.pages:
        ap.error("need --pages or --selftest")
    print(layout_row(args.pages))
    return 0


if __name__ == "__main__":
    sys.exit(main())
