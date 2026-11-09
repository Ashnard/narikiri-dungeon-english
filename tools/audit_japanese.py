"""audit_japanese.py: what Japanese does the built ROM still draw, and where?

The build pipeline models one text system: 0x00-terminated strings inside `charmap_solved.TEXT_REGIONS`, drawn by the
dialogue engine. Everything else on screen is drawn from **glyph runs** - `[count][tile]...` records that index a glyph
list (a table mapping a slot to a VRAM tile) - and those are invisible to `extract.py`/`insert.py`. Each of them used to
be found by a play-tester's screenshot.

This reuses `tools/research/text_census.py`, which finds the lists through the upload seam and the runs through the code
immediates, display-list records and pointer tables that address them, then decodes every run through the list it
belongs to. A run that still decodes to Japanese is text the translation has not converted. Runs that mix Japanese with
ASCII are reported separately: those are usually pointer-table residue rather than a drawn string.

    python -X utf8 tools/audit_japanese.py            # summary plus the work list
    python -X utf8 tools/audit_japanese.py --rom japan  # the same measurement on the Japan dump, for comparison
    python -X utf8 tools/audit_japanese.py --all       # include the mixed runs
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'research'))

import text_census as tc  # noqa: E402


def kana_slots(lst) -> int:
    n = 0
    for code in lst.codes:
        ch = lst.glyph(code) or ''
        if ch and tc.is_japanese(ch):
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom', default='build', help="'build', 'japan', or a path")
    ap.add_argument('--min-jp', type=int, default=2)
    ap.add_argument('--all', action='store_true', help='also list the runs that mix Japanese with ASCII')
    args = ap.parse_args()

    path = {'build': tc.BUILD, 'japan': tc.JAPAN}.get(args.rom, Path(args.rom))
    lists, runs = tc.census(path.read_bytes())

    kana_lists = [lst for lst in lists if kana_slots(lst)]
    pure = [r for r in runs if r['jp'] >= args.min_jp and not r['ascii'] and not r['unknown']]
    mixed = [r for r in runs if r['jp'] >= args.min_jp and (r['ascii'] or r['unknown'])]

    print(f'rom: {path.name}')
    print(f'glyph lists: {len(lists)}  ({len(kana_lists)} still hold kana, '
          f'{sum(kana_slots(l) for l in kana_lists)} kana slots in total)')
    print(f'glyph runs: {len(runs)}, all addressed')
    print(f'  drawing only Japanese      : {len(pure)}')
    print(f'  Japanese mixed with ASCII  : {len(mixed)}   (usually pointer-table residue)')
    print()
    print('lists that still hold kana:')
    for lst in sorted(kana_lists, key=lambda l: l.offset):
        print(f'  {lst.offset:#07X} base {lst.base:#04X} {kana_slots(lst):2d}/{lst.slots:2d} kana slots')
    print()
    print('runs drawing only Japanese (the work list):')
    seen = set()
    for r in sorted(pure, key=lambda r: r['offset']):
        if r['text'] in seen:
            continue
        seen.add(r['text'])
        print(f"  {r['offset']:06X} bank {r['bank']:3d} n={r['count']:2d} refs={len(r['refs']):2d}  {r['text']!r}")
    if args.all:
        print()
        print('runs mixing Japanese with ASCII:')
        for r in mixed:
            print(f"  {r['offset']:06X} bank {r['bank']:3d} n={r['count']:2d} refs={len(r['refs']):2d}  {r['text']!r}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
