"""page_check.py: measure the corpus against the engine's real line breaks.

The box draws **16 cells of 8 px = 128 px** per line, and the engine breaks a line when the composed pen reaches
cell 16 - the overflow character is then redrawn at the head of the next line. With the variable-width font (m3x6 at
16 px, advance ~4.15 px) a line holds about 30 characters, so the old "16 glyphs per line" rule no longer describes
what a player sees and is not used here.

What is still a defect is a break **inside a word**: the glyphs either side of the break are both non-spaces. The
engine does not word-wrap, so a page must carry an explicit line break (`{01}`) before the word that would not fit;
`tools/reflow_controls.py` adds those where the corpus needs them.

Line widths are measured with the renderer's own advance table (`tools/vwf_patch.font_tables`), so the tool and the
ROM cannot disagree about how wide a glyph is. A `{..}` insert is one unit of unknown width - a name or a value the
tool cannot see - so it is measured at a worst-case width (`TOKEN_PX`) and never counted as the non-space side of a
split. `tools/reflow_vwf.py` uses the same widths to lay the corpus out for this box.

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
# What a control token draws, worst case, by its first byte. A `{..}` insert pulls a name/number out of a game table
# and the tool cannot see which one, so the widths are deliberately generous: over-estimating only leaves a line short,
# under-estimating would let the engine auto-wrap inside a word (the defect this module exists to catch).
#   0x03  a text-mode/banner change (no glyph in the line)          4 px
#   0x04  a name insert (DIO / MEL / KLUE, <= 4 glyphs)            18 px
#   0x05  a table insert (item / mark names, up to ~12 glyphs)     50 px
#   0x06  a value insert (a number, a few digits)                  25 px
TOKEN_PX = {"03": 4, "04": 18, "05": 50, "06": 25}
DEFAULT_TOKEN_PX = 25

_adv = None


def __getattr__(name: str):
    """The 16-glyph helpers are gone on purpose: they would silently re-pad the corpus for a grid the VWF replaced."""
    if name in {"LINE", "glyphs", "lines_of", "wrap_page", "glyph_at", "split_at_glyph"}:
        raise RuntimeError(
            f"page_check.{name} is retired: the box wraps at {LINE_PX} px now (variable-width font), not after 16 "
            f"glyphs. Use tools/page_check.py's report or tools/reflow_vwf.py for the corpus.")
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


def token_width(token: str) -> int:
    return TOKEN_PX.get(token[1:3].lower(), DEFAULT_TOKEN_PX)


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
    return DEFAULT_TOKEN_PX


def units(page: str):
    """One entry per thing on screen: (text, pixels, is_token)."""
    out = []
    i = 0
    while i < len(page):
        m = TOKEN.match(page, i)
        if m:
            tok = m.group(0)
            out.append((tok, 0 if tok == LINE_BREAK else token_width(tok), True))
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


def line_px(page: str, line: list[int], u) -> int:
    return sum(u[i][1] for i in line)


def overlong(page: str):
    """The first line the engine would cut, or None: a unit whose *start* is at or past 128 px.

    The engine draws a glyph while its starting cell is < 16 (pen < 128), so the last glyph of a line may legally end
    past 128 - only its *start* matters. A unit starting at 128 is wrapped by the engine, i.e. cut out of this line.
    """
    u, lines, _kinds = layout(page)
    for i, line in enumerate(lines):
        if not line:
            continue
        start = line_px(page, line, u) - u[line[-1]][1]
        if start >= LINE_PX:
            return i, start
    return None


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
    over = overlong(page)
    return {"lines": len(lines), "units": len(u), "splits": splits(page),
            "over": 0 if over is None else over[1]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()
    bad = 0
    over = 0
    long_pages = 0
    pages = 0
    for name, lineno, addr, _ja, en in ins.load_translations():
        for n, page in enumerate(en.split("|"), 1):
            pages += 1
            s = summary(page)
            if s["lines"] > 2:
                long_pages += 1
            if s["over"]:
                over += 1
                if not args.summary:
                    print(f"{addr:06X} p{n}  LINE OVERRUNS {s['over']} px > {LINE_PX}  ({s['lines']} line(s))")
                    print(f"{'':12}{page[:74]!r}")
            if s["splits"]:
                bad += 1
                if not args.summary:
                    print(f"{addr:06X} p{n}  BREAK INSIDE A WORD at {LINE_PX} px  ({s['lines']} line(s))")
                    print(f"{'':12}{page[:74]!r}")
    print(f"\n{pages} pages: {bad} break inside a word, {over} overrun {LINE_PX} px, "
          f"{long_pages} need more than 2 lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
