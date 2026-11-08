"""page_check.py: measure the corpus against the engine's real line breaks.

The box draws **16 cells of 8 px = 128 px** per line, and the engine breaks a line when the composed pen reaches
cell 16 - the overflow character is then redrawn at the head of the next line. With the variable-width font (m3x6 at
16 px, advance ~4.15 px) a line holds about 30 characters, so the old "16 glyphs per line" rule no longer describes
what a player sees and is not used here.

What is still a defect is a break **inside a word**: the glyphs either side of the break are both non-spaces. The
engine does not word-wrap, so a page must carry an explicit line break (`{01}`) before the word that would not fit;
`tools/reflow_controls.py` adds those where the corpus needs them.

Line widths are measured with the renderer's own advance table (`tools/vwf_patch.font_tables`), so the tool and the
ROM cannot disagree about how wide a glyph is. Tokens are one unit of unknown width: a `{..}` insert draws a name or a
number, so it is treated as a 5 px glyph and never counted as the non-space side of a split.

    python -X utf8 tools/page_check.py             # list every page that breaks inside a word
    python -X utf8 tools/page_check.py --summary   # counts only
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert as ins  # noqa: E402

LINE_PX = 128                 # 16 cells of 8 px: the tiles the engine owns for one line
TOKEN = re.compile(r"\{[0-9A-Fa-f]+\}")
LINE_BREAK = "{01}"           # the raw-byte token for the engine's line-break control
TOKEN_PX = 5                  # a name/number insert is a few glyphs wide; see the module docstring

_adv = None


def __getattr__(name: str):
    """The 16-glyph helpers are gone on purpose: they would silently re-pad the corpus for a grid the VWF replaced."""
    if name in {"LINE", "glyphs", "lines_of", "wrap_page", "glyph_at", "split_at_glyph"}:
        raise RuntimeError(
            f"page_check.{name} is retired: the box wraps at {LINE_PX} px now (variable-width font), not after 16 "
            f"glyphs. Use tools/page_check.py's report or tools/reflow_controls.py for the corpus.")
    raise AttributeError(name)


def advances() -> bytes:
    """The renderer's advance table, indexed by (glyph code - 0x20). Cached."""
    global _adv
    if _adv is None:
        import make_font_vwf as mf
        import vwf_patch
        adv, _glyphs = vwf_patch.font_tables(mf.FONT_FILE, mf.SIZE)
        _adv = adv
    return _adv


def width(ch: str) -> int:
    """Pixels the engine advances for one character of the corpus text."""
    if ch == " ":
        return advances()[0]
    code = ord(ch)
    if ch == ".":             # insert.py maps "." to 0xA1, which the composer draws as "."
        code = 0x2E
    elif ch == ",":           # ... and "," to 0x2E, drawn as ","
        code = 0x2C
    if 0x20 <= code < 0x80:
        return advances()[code - 0x20]
    return TOKEN_PX


def units(page: str):
    """One entry per thing on screen: (text, pixels, is_token)."""
    out = []
    i = 0
    while i < len(page):
        m = TOKEN.match(page, i)
        if m:
            out.append((m.group(0), 0 if m.group(0) == LINE_BREAK else TOKEN_PX, True))
            i = m.end()
        else:
            out.append((page[i], width(page[i]), False))
            i += 1
    return out


def layout(page: str):
    """(units, lines, kinds): the units the engine draws, the units on each line, and why each line ended.

    A unit starting at or past 128 px begins the next line - that is the engine's own wrap, kind "auto". The `{01}`
    token begins the next line wherever it stands, kind "explicit"; an explicit break is a choice, so it is not the
    defect this module looks for (a `{01}` placed inside a word is invisible to it: put breaks at spaces).
    A page longer than two lines scrolls, one engine page per two lines, and the same rule applies to each.
    """
    u = units(page)
    lines: list[list[int]] = []
    kinds: list[str] = []
    cur: list[int] = []
    pen = 0
    for i, (text, px, is_token) in enumerate(u):
        if text == LINE_BREAK and is_token:
            lines.append(cur)
            kinds.append("explicit")
            cur, pen = [], 0
            continue
        if pen >= LINE_PX:
            lines.append(cur)
            kinds.append("auto")
            cur, pen = [], 0
        cur.append(i)
        pen += px
    lines.append(cur)
    return u, lines, kinds


def splits(page: str) -> bool:
    """True when an **automatic** line break falls inside a word: non-space, non-token glyphs on both sides."""
    u, lines, kinds = layout(page)
    for i, kind in enumerate(kinds):
        if kind != "auto":
            continue
        line, nxt = lines[i], lines[i + 1]
        if not line or not nxt:
            continue
        before, after = u[line[-1]], u[nxt[0]]
        if before[2] or after[2]:            # an insert token: its width is not known
            continue
        if before[0] != " " and after[0] != " ":
            return True
    return False


def summary(page: str) -> dict:
    u, lines, kinds = layout(page)
    return {"lines": len(lines), "units": len(u), "splits": splits(page)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()
    bad = 0
    long_pages = 0
    pages = 0
    for name, lineno, addr, _ja, en in ins.load_translations():
        for n, page in enumerate(en.split("|"), 1):
            pages += 1
            s = summary(page)
            if s["lines"] > 2:
                long_pages += 1
            if s["splits"]:
                bad += 1
                if not args.summary:
                    print(f"{addr:06X} p{n}  BREAK INSIDE A WORD at {LINE_PX} px  ({s['lines']} line(s))")
                    print(f"{'':12}{page[:74]!r}")
    print(f"\n{pages} pages: {bad} break inside a word, {long_pages} need more than 2 lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
