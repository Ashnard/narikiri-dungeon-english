"""label_patch.py: translate the shop labels, which are drawn from glyph runs, not from dialogue strings.

The shop screens do not use the dialogue engine. Each label is a run `[count][tile]...` indexing a glyph list: slot
`i` of the list holds the character code drawn for tile `base+i`, and the run's tiles say which slots it uses. Runs
share slots, so a label cannot simply be overwritten where it stands - the English goes into slots nothing else
addresses, and the run's tiles are repointed at them. The count (the label's width) cannot change, so the English must
be exactly as many characters as the Japanese label.

Table: label, run address, list address, the slots to use, and the English. Each row asserts the bytes it is about to
replace, so a ROM edit or a wrong slot aborts instead of corrupting a screen.

    python -X utf8 tools/label_patch.py --apply    # write build/topnd_en.gbc
    python -X utf8 tools/label_patch.py --check    # verify only
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / 'build' / 'topnd_en.gbc'

# (label, run address, list address, base tile, target slots, English, expected run bytes)
#
# The target slots are free: no other run in the list addresses them (work/free_slots.py). English length must equal the
# run's count, and the expected run bytes are what the Japan dump holds, so the patch cannot land twice or drift.
#
# EMPTY ON PURPOSE (Beta6). The slots this table used came from the census's run list, which does not include the shop's
# category runs (0x120CE/0x120D5/0x120D9/0x120E4) - the census only reports runs it can tie to an upload site. So `ITM`
# landed on ガルド's slots (the price line read `552 ITM`), `GOODS` on コスチューム's, and `BY`/`SL` on アクセサリー's
# (`YSLサリS`). The list has to be re-lettered in one pass - one slot per distinct character, every run repointed - which
# is the plan in docs/archive/leftover-japanese.md. Until then the untouched Japanese labels are back, which draws consistently.
LABELS = []

# The buy/sell selector: one run that draws two words (`かう` at positions 2-3, `うる` at 6-7, sharing the `う` slot).
# Disabled with the table above for the same reason.
SELECTOR = None

EXPECT_SLOT = {}


def _dump():
    """The Japan dump, which is what the target slots must still match (they are free slots, so untouched)."""
    import sys as _sys
    _sys.path.insert(0, str(ROOT / 'tools'))
    import insert
    return insert.ROM.read_bytes()


def apply(image, check_only=False):
    """Write the labels into `image` (a bytearray). Returns the number of bytes changed."""
    changed = 0
    dump = _dump()
    for label, run, lst, base, slots, english, expect_run in LABELS:
        if len(english) != len(slots):
            raise SystemExit(f'{label}: {len(english)} characters for {len(slots)} slots')
        got_run = bytes(image[run:run + len(expect_run)])
        if got_run != expect_run:
            raise SystemExit(f'{label}: run at {run:#06X} is {got_run.hex()}, expected {expect_run.hex()}')
        got_slots = bytes(image[lst + 3 + s] for s in slots)
        if got_slots != EXPECT_SLOT[label]:
            raise SystemExit(f'{label}: slots at {lst:#06X} are {got_slots.hex()}, '
                             f'expected {EXPECT_SLOT[label].hex()}')
        if check_only:
            continue
        for i, slot in enumerate(slots):
            image[lst + 3 + slot] = ord(english[i])
        for i, slot in enumerate(slots):
            image[run + 1 + i] = base + slot
        changed += 2 * len(slots)

    # the buy/sell selector: four positions, each repointed to its own slot
    if SELECTOR is None:
        return changed
    run, lst, base = SELECTOR['run'], SELECTOR['list'], SELECTOR['base']
    got_run = bytes(image[run:run + len(SELECTOR['expect_run'])])
    if got_run != SELECTOR['expect_run']:
        raise SystemExit(f'buy/sell: run at {run:#06X} is {got_run.hex()}, '
                         f'expected {SELECTOR["expect_run"].hex()}')
    for pos, (slot, _ch) in SELECTOR['positions'].items():
        if image[lst + 3 + slot] != dump[lst + 3 + slot]:
            raise SystemExit(f'buy/sell: slot {slot} was modified before the patch')
    if not check_only:
        for pos, (slot, ch) in SELECTOR['positions'].items():
            image[lst + 3 + slot] = ord(ch)
            image[run + pos] = base + slot
        changed += 2 * len(SELECTOR['positions'])
    return changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if not BUILD.is_file():
        raise SystemExit('no build yet (run tools/build.py)')
    image = bytearray(BUILD.read_bytes())
    changed = apply(image, check_only=not args.apply)
    if args.apply:
        BUILD.write_bytes(bytes(image))
        print(f'== translated {len(LABELS)} glyph-run labels ({changed} bytes)')
    else:
        print(f'== {len(LABELS)} labels verified')
    return 0


if __name__ == '__main__':
    sys.exit(main())
