"""find_suspect.py: find translated slots that are probably not prose.

`insert.py` refuses to write into a 24-bit pointer record, but the engine also uses 16-bit window pointer tables in both
byte orders (ruling D15), and a 16-bit value can easily decode as a one-character "string". Translating such a slot
corrupts a pointer table, which is exactly the shape of "a room transition loaded a battle": the game follows a
corrupted destination.

This lists candidate slots, most suspicious first:
  - 2-byte slots whose bytes form a value in a plausible pointer range,
  - 1-character slots (a lone glyph is rarely a real message),
  - slots whose original contains control bytes other than the 0x02 page break.

    python -X utf8 tools/find_suspect.py [--limit 40]
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert  # noqa: E402
import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"


def looks_pointer(raw):
    """A 2-byte little-endian value in the ROM/VRAM window ranges is a plausible pointer, not a string."""
    if len(raw) != 2:
        return None
    v = raw[0] | (raw[1] << 8)
    if 0x4000 <= v <= 0x7FFF or 0x0000 <= v <= 0x3FFF or 0xC000 <= v <= 0xDFFF:
        return v
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=40)
    args = ap.parse_args()

    data = ROM.read_bytes()
    rows = insert.load_translations()

    score = []
    for name, lineno, addr, _jp, en in rows:
        raw, length = insert.string_at(data, addr)
        decoded = cs.decode(raw, 0)
        reasons = []
        v = looks_pointer(raw)
        if v is not None:
            reasons.append(f"2-byte value {v:#06X} is in a pointer range")
        if length == 1:
            reasons.append("single-character slot")
        ctrl = [b for b in raw if b > 0x7E and b != 0xA1]
        if ctrl:
            reasons.append(f"{len(ctrl)} high control byte(s)")
        if reasons:
            score.append((len(reasons), addr, length, decoded, en, reasons))

    score.sort(key=lambda r: (-r[0], r[1]))
    print(f"{len(score)} suspicious of {len(rows)} translated slots\n")
    for n, addr, length, decoded, en, reasons in score[:args.limit]:
        print(f"{addr:#08X} len={length}  {decoded!r} -> {en!r}")
        for r in reasons:
            print(f"      {r}")
    if len(score) > args.limit:
        print(f"\n... and {len(score) - args.limit} more")


if __name__ == "__main__":
    main()
