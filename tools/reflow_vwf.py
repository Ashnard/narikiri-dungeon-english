"""reflow_vwf.py: lay every dialogue page out for the VWF's 128 px line.

The engine does not word-wrap: whatever glyph starts at or past 128 px is pushed to the next line, even mid-word. So a
page is authored as *lines*, and a line break is the engine's own line-break control, the raw-byte token `{01}` (one
byte, the same as the space it replaces). This tool rebuilds that layout from the words:

  * every run of spaces collapses to one (the corpus still carries the old 16-glyph padding - it shows as a wide gap
    mid-line, e.g. `A CHILD HOLDS   GREAT PROMISE.`);
  * words are packed greedily into lines that fit 128 px, measured with the renderer's own advance table and
    worst-case widths for the `{..}` inserts (`tools/page_check.py` carries the table);
  * a line break is written as `{01}` wherever the next word does not fit.

The substitution is **length-neutral to shrinking**: words keep their bytes, each inter-word space becomes one space or
one `{01}`, and the removed padding only shortens the string - so a row that used to fit its slot still does, and the
tool refuses any row a re-flow would make longer.

Rows whose page has a single word wider than a line are left alone and reported (they need wording, not layout).
The costume encyclopedia's description rows are skipped: they are printed into their own 32-cell field.

    python -X utf8 tools/reflow_vwf.py --dry-run
    python -X utf8 tools/reflow_vwf.py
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


def word_px(word: str) -> int:
    return sum(px for _text, px, _is_token in pc.units(word))


def word_atoms(word: str):
    """A word as drawable atoms: a token is one atom, every other character is its own atom."""
    out = []
    i = 0
    while i < len(word):
        m = pc.TOKEN.match(word, i)
        if m:
            tok = m.group(0)
            out.append((tok, pc.token_width(tok), True))
            i = m.end()
        else:
            out.append((word[i], pc.width(word[i]), False))
            i += 1
    return out


def reflow_page(page: str) -> str | None:
    """`page` word-wrapped to 128 px lines joined by `{01}`, or None if it cannot be laid out.

    A word wider than a line is refused when it contains letters (breaking it would split a word). A run of insert
    tokens is not a word - `{05C067}+{05C068}` is "GOLD GEL+RED GEL" - so it may be broken between its atoms.
    """
    words = page.replace(pc.LINE_BREAK, " ").split()
    if not words:
        return page
    space = pc.width(" ")
    atoms: list[tuple[str, int, bool]] = []
    for w in words:
        wpx = word_px(w)
        if wpx <= pc.LINE_PX:
            atoms.append((w, wpx, True))
            continue
        parts = word_atoms(w)
        if any(not is_token and text.isalpha() for text, _px, is_token in parts):
            return None
        for j, (text, px, is_token) in enumerate(parts):
            atoms.append((text, px, j == 0))
    lines: list[str] = []
    cur = ""
    cur_px = 0
    for text, px, space_before in atoms:
        gap = space if (cur and space_before) else 0
        if cur and cur_px + gap + px > pc.LINE_PX:
            lines.append(cur)
            cur, cur_px, gap = "", 0, 0
        cur += (" " if (cur and space_before) else "") + text
        cur_px += gap + px
    lines.append(cur)
    return pc.LINE_BREAK.join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    dump = ins.ROM.read_bytes()
    keep = {row[2] for row in ins.load_translations()}
    descriptions = {off for _table_at, off in fd.entries(dump)}
    manual = {row[2] for row in ins._read_table(ins.MANUAL, "manual.txt")} if ins.MANUAL.is_file() else set()

    total_changed = total_barred = total_long = 0
    for path in (ins.TRANSLATIONS, ins.MANUAL):
        if not path.is_file():
            continue
        out = []
        changed = barred = long_word = 0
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
            pages = [reflow_page(page) for page in en.split("|")]
            if any(p is None for p in pages):
                long_word += 1
                print(f"  {addr:06X} has a word wider than a line - left for wording")
                out.append(line)
                continue
            candidate = "|".join(pages)
            if candidate == en:
                out.append(line)
                continue
            end = dump.find(b"\x00", addr)
            slot = end - addr
            if len(ins.encode(candidate)) > slot:
                barred += 1
                print(f"  {addr:06X} would need {len(ins.encode(candidate))} bytes, slot is {slot} - left alone")
                out.append(line)
                continue
            changed += 1
            out.append(parts[0] + "\t" + candidate)
        if not args.dry_run and (changed or barred or long_word):
            path.write_text("\n".join(out) + "\n", encoding="utf-8")
        verb = "would reflow" if args.dry_run else "reflowed"
        print(f"== {path.name}: {verb} {changed} row(s), {barred} refused for slot, {long_word} with an over-wide word")
        total_changed += changed
        total_barred += barred
        total_long += long_word
    print(f"== {total_changed} row(s) reflowed, {total_barred} refused, {total_long} need wording")
    return 0


if __name__ == "__main__":
    sys.exit(main())
