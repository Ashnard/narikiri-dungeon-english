"""find_control_loss.py: translated slots whose control-code sequence no longer matches the original.

The text engine's strings carry inline control codes (0x02 page break, 0x03-0x06 with the widths in CONTROL_WIDTH, which
consume arguments). A translation that drops one, or writes a different sequence, changes what the engine - and the
script that owns the string - sees next. That is the shape of "the dialogue plays, then the title screen appears".

The comparison is on the *sequence of codes*, not on byte offsets: the first version compared total encoded length against
an offset in the Japanese and produced 1170 false positives.

    python -X utf8 tools/find_control_loss.py [--bank 2] [--limit 30]
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert  # noqa: E402
import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
CONTROL_CODES = set(pc.CONTROL_WIDTH) | {0x02}


def codes_in(data):
    """Control codes in order, skipping each one's operand bytes. Page breaks are ignored: they are layout."""
    out, i = [], 0
    while i < len(data):
        b = data[i]
        if b in CONTROL_CODES:
            if b != 0x02:
                out.append(b)
            i += pc.CONTROL_WIDTH.get(b, 1)
        else:
            i += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=lambda s: int(s, 0), default=None)
    ap.add_argument("--limit", type=int, default=30)
    args = ap.parse_args()

    data = ROM.read_bytes()
    rows = insert.load_translations()
    bad = []
    for name, lineno, addr, _jp, en in rows:
        if args.bank is not None and addr // 0x4000 != args.bank:
            continue
        raw, length = insert.string_at(data, addr)
        want = codes_in(raw)
        got = codes_in(insert.encode(en))
        if want != got:
            bad.append((addr, want, got, pc.decode(raw, 0), en))

    print(f"{len(bad)} translations change the control-code sequence"
          + (f" in bank {args.bank}" if args.bank is not None else ""))
    for addr, want, got, jp, en in bad[:args.limit]:
        print(f"\n  {addr:#08X} bank {addr // 0x4000}  codes {want} -> {got}")
        print(f"    JP: {jp[:90]!r}")
        print(f"    EN: {en[:90]!r}")


if __name__ == "__main__":
    main()
