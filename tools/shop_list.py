"""shop_list.py: re-letter the shop's glyph list in one pass.

A glyph list is an alphabet: slot `i` holds the character code drawn when a run uses tile `base+i`. The shop's labels
share slots, so they cannot be translated one at a time - `コスチューム` and `アクセサリー` both draw slot 35, and `Б`/`S`
are not the same letter. The fix is to treat the list as what it is: write one slot per distinct character the English
needs, then repoint **every** run in the list at the right slots.

That is only safe with the complete run set, which the census does not give (it only reports runs it can tie to an
upload site - the omission that broke the Beta4/Beta5 patches). `work/shop_runs.py` enumerates the block by offset instead,
and `check.py`'s guard decodes every one of them afterwards, so a run left un-repointed shows up as a failure rather
than as garbage on screen.

    python -X utf8 tools/shop_list.py --apply
    python -X utf8 tools/shop_list.py --check
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))

import insert as ins  # noqa: E402

BUILD = ROOT / 'build' / 'topnd_en.gbc'

LIST = 0x1210F
BASE = 0x72            # base = header[0] + header[2]; the runs index BASE + slot
SLOTS = 57             # the runs reach slot 56, so the code array is 57 bytes
CODES = LIST + 3

# One slot per distinct character the shop labels need. **Slot 8 must stay a space**: the item rows on these screens are
# drawn with tile `0x7A` (= slot 8) as the padding run between the item name and the quantity, and in the Japan dump that
# slot holds `0xA5`, the middle dot `・`. Writing `H` there - which is where a plain A..Z alphabet puts it - made every
# shop row read `BLUE GELHHHHHH30`. The play-test screenshots caught it.
ALPHABET = 'ABCDEFGH' + ' ' + 'ILMNORSTUY?X'
PAD_SLOT = 8

# (run, count, English) - the count is the run's width and cannot change; short words are padded with spaces.
RUNS = [
    (0x12095, 8, 'NOTHING '),   # なにもありません  (nothing here)
    (0x120C5, 4, 'SUM '),       # ぜんぶで          (total)
    (0x120CA, 3, 'GLD'),        # ガルド            (the price suffix)
    (0x120CE, 6, 'OUTFIT'),     # コスチューム      (costume)
    (0x120D5, 3, 'BDG'),        # バッジ            (badge)
    (0x120D9, 6, 'ACCESS'),     # アクセサリー      (accessory)
    (0x120E0, 3, 'MED'),        # くすり            (medicine)
    (0x120E4, 8, 'STORY   '),   # シナリオアイテム  (story item)
    (0x120ED, 4, 'FOOD'),       # たべもの          (food)
    (0x120F2, 3, 'ITM'),        # どうぐ            (tools)
    (0x120F6, 8, 'GOODS   '),   # しゅうしゅうひん  (collectibles)
]

# Overwrite only the lettering. Leave the arrows, step sizes, two live
# limit digits and the quantity cursor at their original positions.
PARTS = {
    0x12065: {5: 'SUB', 14: 'ADD'},
    0x12076: {5: 'SUB', 14: 'ADD'},
    0x1209E: {1: 'GOT'},
    0x120A3: {2: 'BUY?  MAX ', 14: '   '},
    0x120B4: {2: 'SELL? MAX ', 14: '   '},
}

# The selector has a 14-tile row. The original two-tile words leave enough
# blank cells to spell BUY and SELL in place. Patch the row by position.
SELECTOR = (0x12012, 14, {2: 'B', 3: 'U', 4: 'Y', 6: 'S', 7: 'E', 8: 'L', 9: 'L'})
SELECTOR_EXPECT = bytes([0x0E, 0x00, 0x72, 0x73, 0x00, 0x00, 0x73, 0x74,
                         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])


def check_alphabet() -> None:
    need = set(' ')
    for _run, _count, english in RUNS:
        need.update(english)
    need.update(SELECTOR[2].values())
    if len(ALPHABET) > SLOTS:
        raise SystemExit('shop alphabet exceeds the tile allocation')
    for parts in PARTS.values():
        for word in parts.values():
            need.update(word)
    missing = sorted(need - set(ALPHABET))
    if missing:
        raise SystemExit(f'alphabet is missing {missing}')
    if len(RUNS) != 11:
        raise SystemExit('RUNS must cover all 11 plain shop labels')
    if ALPHABET[PAD_SLOT] != ' ':
        raise SystemExit('slot 8 must hold a space: it is the item rows\' padding tile (0x7A)')
    if len(set(ALPHABET)) != len(ALPHABET):
        raise SystemExit('alphabet has duplicate characters')
    for run, count, english in RUNS:
        if len(english) != count:
            raise SystemExit(f'{run:#06X}: {len(english)} characters in a {count} wide run')


def apply(image, check_only=False):
    check_alphabet()
    changed = 0
    if not check_only:
        for row, parts in PARTS.items():
            for start, word in parts.items():
                for offset, ch in enumerate(word, start):
                    image[row + offset] = BASE + ALPHABET.index(ch)
                    changed += 1
        for i, ch in enumerate(ALPHABET):
            image[CODES + i] = ord(ch)
        for run, count, english in RUNS:
            for pos, ch in enumerate(english):
                image[run + 1 + pos] = BASE + ALPHABET.index(ch)
        run, count, places = SELECTOR
        for pos, ch in places.items():
            image[run + pos] = BASE + ALPHABET.index(ch)
        changed += len(ALPHABET) + sum(c for _r, c, _e in RUNS) + len(places)
    return changed


def verify(image):
    """Decode every run in the list; returns the labels, raising if any is not the English we wrote."""
    out = {}
    for row, parts in PARTS.items():
        if image[row] != (4 if row == 0x1209E else 16):
            raise SystemExit(f'Invalid quantity row at {row:#x}')
        for start, word in parts.items():
            tiles = image[row+start:row+start+len(word)]
            if any(not BASE <= t < BASE + SLOTS for t in tiles) or bytes(image[CODES+t-BASE] for t in tiles) != word.encode():
                raise SystemExit(f'Expected {word} at {row+start:#x}')
        if row in (0x120A3, 0x120B4) and image[row+12:row+14] != bytes(2):
            raise SystemExit(f'Quantity limit cells overwritten at {row:#x}')
        if row in (0x12065, 0x12076):
            arrows = (0xF6, 0xF7) if row == 0x12065 else (0xF5, 0xF4)
            if (image[row+1], image[row+10]) != arrows:
                raise SystemExit(f'Quantity arrows overwritten at {row:#x}')
        out[row] = ' '.join(parts.values())
    for run, count, english in RUNS:
        tiles = image[run + 1:run + 1 + count]
        text = ''.join(chr(image[CODES + t - BASE]) if BASE <= t < BASE + SLOTS else '?'
                       for t in tiles)
        if text != english:
            raise SystemExit(f'{run:#06X}: draws {text!r}, expected {english!r}')
        out[run] = text
    run, count, places = SELECTOR
    drawn = ''.join(chr(image[CODES + t - BASE]) if BASE <= t < BASE + SLOTS else ' '
                    for t in image[run + 1:run + 1 + count])
    for pos, ch in places.items():
        if drawn[pos - 1] != ch:
            raise SystemExit(f'selector draws {drawn!r} at {run:#06X}, expected {ch!r} at {pos}')
    out[run] = drawn
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.apply and args.check:
        raise SystemExit('pick one of --apply / --check')
    if not BUILD.is_file():
        raise SystemExit('no build yet (run tools/build.py)')
    image = bytearray(BUILD.read_bytes())
    changed = apply(image, check_only=not args.apply)
    if args.apply:
        BUILD.write_bytes(bytes(image))
        labels = verify(image)
        print(f'== re-lettered the shop list: {len(ALPHABET)} slots, {len(RUNS)} labels, '
              f'{len(SELECTOR[2])} selector positions ({changed} bytes)')
        for addr, text in labels.items():
            print(f'   {addr:06X} {text!r}')
    else:
        labels = verify(image)
        print(f'== shop list verified: ' + ', '.join(t.strip() for t in labels.values()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
