"""check_slots.py: report every translation that does not fit its slot, instead of stopping at the first.

insert.py raises on the first overflow, which makes a batch of edits slow to converge. This reads the same tables and
lists every offender with the excess, so a whole batch can be fixed in one pass.

    python -X utf8 tools/research/check_slots.py [--prefix 06C] [--bank 27]
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import insert  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=lambda s: int(s, 0), default=None)
    args = ap.parse_args()

    data = insert.ROM.read_bytes()
    rows = insert.load_translations()
    bad = []
    for name, lineno, addr, _jp, en in rows:
        if args.bank is not None and addr // 0x4000 != args.bank:
            continue
        try:
            enc = insert.encode(en)
        except Exception as exc:
            bad.append((addr, name, lineno, f"encode: {exc}", en))
            continue
        _raw, slot = insert.string_at(data, addr)
        if len(enc) > slot:
            bad.append((addr, name, lineno, f"{len(enc)} bytes in slot {slot} (+{len(enc) - slot})", en))

    if not bad:
        print("all rows fit")
        return
    print(f"{len(bad)} row(s) do not fit:")
    for addr, name, lineno, why, en in bad:
        print(f"  {addr:#08X}  {name}:{lineno}  {why}")
        print(f"      {en!r}")


if __name__ == "__main__":
    main()
