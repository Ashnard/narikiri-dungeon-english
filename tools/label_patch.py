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
LABELS = [
    ('food',     0x120ED, 0x1210F, 0x72, [21, 22, 23, 24], 'FOOD',
     bytes([0x04, 0xA4, 0xA5, 0x7D, 0xA6])),
    ('medicine', 0x120E0, 0x1210F, 0x72, [25, 26, 27], 'MED',
     bytes([0x03, 0x86, 0x77, 0x7F])),
    ('tools',    0x120F2, 0x1210F, 0x72, [28, 29, 30], 'ITM',
     bytes([0x03, 0xA7, 0x73, 0xA8])),
    # The category column is six glyphs wide, so an eight character label wraps mid-word (`TREASU` / `RE じ` on the
    # play-test screenshot). GOODS fits one line and still reads.
    ('collect',  0x120F6, 0x1210F, 0x72, [31, 32, 33, 34, 35, 36, 37, 38], 'GOODS   ',
     bytes([0x08, 0x83, 0xA9, 0x73, 0x83, 0xA9, 0x73, 0xAA, 0x82])),
    ('poss',     0x11890, 0x12B95, 0x92, [18, 19, 20], 'OWN',
     bytes([0x03, 0x92, 0x93, 0x94])),
]

# The buy/sell selector is one run that draws two words: `かう` at positions 1-2 and `うる` at 5-6, sharing the `う`
# slot. English cannot share a slot there (`BUY`/`SELL` differ at the second letter), so each of the four positions is
# repointed to its own slot. "BY" / "SL" is what the user asked for - the run gives each word only two glyphs.
SELECTOR = {
    'run': 0x12012,
    'list': 0x1210F,
    'base': 0x72,
    'expect_run': bytes([0x0E, 0x00, 0x72, 0x73, 0x00, 0x00, 0x73, 0x74, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]),
    'positions': {2: (39, 'B'), 3: (40, 'Y'), 6: (41, 'S'), 7: (42, 'L')},
}

EXPECT_SLOT = {
    'food': bytes([0xC2, 0x3F, 0x28, 0x14]),
    'medicine': bytes([0x29, 0x0F, 0x1D]),
    'tools': bytes([0xE7, 0x9C, 0xF5]),
    'collect': bytes([0x7D, 0x80, 0x84, 0x70, 0xB0, 0x94, 0xFB, 0x72]),
    'poss': bytes([0xD9, 0x14, 0xB7]),
}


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
