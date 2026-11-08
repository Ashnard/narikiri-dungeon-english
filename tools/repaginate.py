#!/usr/bin/env python3
"""Restore the Japanese page count on rows that lost their page breaks.

Some translations collapsed the Japanese pages into one block (no `|`), so the
whole scene scrolls instead of advancing page by page. This tool re-paginates
such a row: it splits the English at word/sentence boundaries into exactly as
many pages as the Japanese string has 0x02 breaks, preferring sentence ends,
and keeps every split length-neutral (a space or an `{01}` becomes `|`).

It writes an out.tsv (ADDR TAB ENGLISH) that `tools/merge_vwf_batch.py` then
validates and merges - the merge is the guard, this tool only proposes the
pagination.

    python -X utf8 tools/repaginate.py --dry-run
    python -X utf8 tools/repaginate.py --out work/tl/repaginated.out.tsv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import form_descriptions  # noqa: E402
import insert  # noqa: E402
import page_check  # noqa: E402

SENTENCE_END = (".", "!", "?")


def _atoms(text: str):
    """Split text into (word, separator) atoms; separators are spaces or {01}."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        j = i
        while j < n and text[j] != " " and not (text[j] == "{" and text[j:j + 4] == "{01}"):
            j += 1
        word = text[i:j]
        sep = ""
        if j < n:
            if text[j] == " ":
                sep = " "
                j += 1
            else:
                sep = "{01}"
                j += 4
        if word:
            out.append((word, sep))
        elif sep:
            out.append(("", sep))
        i = j
    return out


def _units(text: str):
    """Split into units ready for splitting: (text, separator_after)."""
    atoms = _atoms(text)
    units = []
    for k, (word, sep) in enumerate(atoms):
        if not word:
            continue
        units.append((word, sep))
    return units


def split_pages(text: str, pages: int):
    """Return a list of `pages` strings, or None if the row cannot be split."""
    units = _units(text)
    n = len(units)
    if pages < 2 or n < pages:
        return None
    total = sum(len(u[0]) + (1 if u[1] else 0) for u in units)
    avg = total / pages
    # dynamic programming over unit boundaries: cost = sum of squared raggedness,
    # plus a penalty for splitting mid-sentence (previous unit not sentence-final)
    INF = float("inf")
    best = [[INF] * (pages + 1) for _ in range(n + 1)]
    prev = [[None] * (pages + 1) for _ in range(n + 1)]
    best[0][0] = 0
    for p in range(1, pages + 1):
        for i in range(1, n + 1):
            # last page takes units[j:i]
            acc = 0
            for j in range(i - 1, -1, -1):
                acc += len(units[j][0]) + (1 if units[j][1] else 0)
                if acc > avg * 2.2:
                    break
                if best[j][p - 1] == INF:
                    continue
                pen = 0.0
                if j > 0:
                    last = units[j - 1][0]
                    if not last.endswith(SENTENCE_END):
                        pen = 900.0
                if j == 0 and p > 1:
                    continue
                c = best[j][p - 1] + (acc - avg) ** 2 + pen
                if c < best[i][p]:
                    best[i][p] = c
                    prev[i][p] = j
    if best[n][pages] == INF:
        return None
    cuts = []
    i, p = n, pages
    while p > 0:
        j = prev[i][p]
        cuts.append((j, i))
        i, p = j, p - 1
    cuts.reverse()
    pages_out = []
    for (a, b) in cuts:
        chunk = ""
        for k in range(a, b):
            word, sep = units[k]
            chunk += word
            if k < b - 1:
                chunk += sep
        pages_out.append(chunk)
    return pages_out


def plan(rows, dump):
    out = []
    for addr, text in rows:
        end = dump.find(b"\x00", addr)
        raw = dump[addr:end]
        pages = raw.count(0x02) + 1
        if text.count("|") >= pages - 1:
            continue
        pieces = split_pages(text, pages)
        if not pieces:
            out.append((addr, pages, None, text))
            continue
        out.append((addr, pages, "|".join(pieces), text))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "work" / "tl" / "repaginated.out.tsv"))
    ap.add_argument("--show", type=int, default=3)
    args = ap.parse_args()

    dump = insert.ROM.read_bytes()
    desc = {off for _, off in form_descriptions.entries(dump)}
    rows = []
    for r in insert.load_translations():
        addr = r[2]
        if addr in desc:
            continue
        rows.append((addr, r[4]))
    planned = plan(rows, dump)
    todo = [p for p in planned if p[2]]
    refused = [p for p in planned if not p[2]]
    print(f"{len(todo)} row(s) need page breaks, {len(refused)} could not be split")
    # how full the current pages are: a page owns 2 lines = 256 px
    over = []
    for addr, pages, new, old in planned:
        px = sum(w for _, w, _ in page_check.units(old.replace("|", " ")))
        if px > pages * 256:
            over.append((addr, pages, px))
    if over:
        print(f"{len(over)} row(s) would scroll even at the Japanese page count "
              f"(page merging/pacing decision pending - see docs/decisions.md D29)")
        for addr, pages, px in over[:10]:
            print(f"  {addr:06X}: {px} px over {pages} pages")
    if args.show:
        for addr, pages, new, old in todo[:args.show]:
            print(f"\n{addr:06X} -> {pages} pages")
            print("  " + new)
    for addr, pages, _, old in refused[:10]:
        print(f"  refused {addr:06X} ({pages} pages, {len(old)} chars)")
    if args.dry_run:
        return 0
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(f"{a:06X}\t{new}\n" for a, _, new, _ in todo), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
