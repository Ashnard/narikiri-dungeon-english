"""page_check.py: catch translations that will look wrong in the box, which byte-level checks cannot see.

The text box shows 2 lines of 16 characters and the engine wraps MID-WORD, so a page whose 16th character is not a
space cuts a word in half ("AND FOUND A DAZZ / LING LIGHT."). The fix is padding line 1 out to 16 characters, which is
what `tools/fix_wraps.py` does for every page whose slot has room.

A page longer than 32 characters is NOT a defect: the game scrolls within the page (press A and the rest appears), so
it is reported separately as informational. An earlier version of this tool called those "truncated" and sent me
looking for 89 bugs that did not exist.

    python -X utf8 tools/page_check.py             # list violations
    python -X utf8 tools/page_check.py --summary   # counts only
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import insert as ins  # noqa: E402

# The box shows 2 lines and the engine wraps at LINE glyphs. This was 16 until the wrap patch in tools/build.py raised
# the ROM's limit to 18, which uses the two columns that were going to waste. Change it here and in fix_wraps if the
# ROM patch changes again.
# 16 is what the shipped build uses (WRAP18 is off). The box interior is cols 2..18, so the real ceiling is 17.
# 16: the shipped width. 17 fits the box but a 17-glyph line needs zero padding, which fuses words.
LINE = 16

TOKEN = re.compile(r"\{[0-9A-Fa-f]+\}")


def glyphs(page):
    """Length of a page as the box will see it: tokens are one glyph, and the token text itself is not printed."""
    return len(TOKEN.sub("x", page))


def lines_of(page):
    """Chop a page into the lines the engine will actually draw (LINE glyphs each, last one shorter)."""
    out, cur, n, i = [], "", 0, 0
    while i < len(page):
        m = TOKEN.match(page, i)
        piece = m.group(0) if m else page[i]
        i = m.end() if m else i + 1
        cur += piece
        n += 1
        if n == LINE:
            out.append(cur)
            cur, n = "", 0
    if cur:
        out.append(cur)
    return out


def wrap_page(page):
    """Canonical layout of a page as a string: greedy word wrap to LINE glyphs.

    Every line except the last is padded to LINE, and NEVER by zero: when a line happens to end exactly on LINE the
    separator still has to exist, or joining the lines deletes the space and fuses two words ("GOOD WITH" -> "GOODWITH"
    in the stored bytes). The extra space lands at the start of the next line, which reads as a one-column indent
    rather than a corrupted word.
    """
    if glyphs(page) <= LINE:
        return page
    words = [w for w in re.split(r" +", page.strip()) if w]
    if not words:
        return page
    lines, cur = [], ""
    for word in words:
        candidate = word if not cur else cur + " " + word
        # Content must stop one glyph short of LINE. The engine breaks when the column reaches LINE, i.e. AFTER writing
        # LINE glyphs, so the glyph at index LINE-1 has to be a space or the break falls inside a word. Filling to LINE
        # leaves no separator - and in string form it fuses the two words ("START"+"HERE" -> "STARTHERE"). Stopping at
        # LINE-1 always leaves one. This is also why widening the wrap gains anything: usable content per line is
        # LINE-1, so 16 -> 17 takes it from 15 to 16.
        if glyphs(candidate) <= LINE - 1:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    out = []
    for idx, line in enumerate(lines):
        if idx < len(lines) - 1:
            out.append(line + " " * (LINE - glyphs(line)))
        else:
            out.append(line)
    return "".join(out)


def glyph_at(page, count):
    """The character occupying glyph position `count` (0-based), where a {TOKEN} counts as one glyph.

    Tokens are several characters but ONE glyph on screen, so a character-index test checks the wrong position on any
    page containing one. That inflated the mid-word count: "{03D9}1:NO CLOUD,    EH?" breaks cleanly at glyph 16 but
    fails a test at character 15, which lands inside the token.
    """
    seen = 0
    i = 0
    while i < len(page):
        m = TOKEN.match(page, i)
        if m:
            if seen == count:
                return m.group(0)
            seen += 1
            i = m.end()
            continue
        if seen == count:
            return page[i]
        seen += 1
        i += 1
    return ""


def split_at_glyph(page, count):
    """(first `count` glyphs, the rest) - how the box will actually break the page."""
    seen = 0
    i = 0
    while i < len(page):
        m = TOKEN.match(page, i)
        if m:
            if seen == count:
                return page[:i], page[i:]
            seen += 1
            i = m.end()
            continue
        if seen == count:
            return page[:i], page[i:]
        seen += 1
        i += 1
    return page, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()

    too_long = mid_word = 0
    for name, lineno, addr, _, en in ins.load_translations():
        for n, page in enumerate(en.split("|"), 1):
            g = glyphs(page)
            # A page over 2*LINE glyphs scrolls rather than being truncated, so it is only informational - but it still
            # wraps at every LINE boundary, so it must not skip the mid-word test below.
            if g > 2 * LINE:
                too_long += 1
            # A page is correctly laid out when the words on each drawn line match the canonical wrap.
            stored = [re.split(r" +", l.strip()) for l in lines_of(page) if l.strip()]
            canon = [re.split(r" +", l.strip()) for l in lines_of(wrap_page(page)) if l.strip()]
            if stored != canon:
                mid_word += 1
                if not args.summary:
                    print(f"{addr:06X} p{n}  not canonically wrapped\n{'':12}{page[:LINE + 6]!r}")
                continue
    print(f"\n{too_long} page(s) over {2 * LINE} glyphs, {mid_word} that wrap mid-word")


if __name__ == "__main__":
    main()
