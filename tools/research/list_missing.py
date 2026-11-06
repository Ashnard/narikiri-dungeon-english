"""list_missing.py: show the extracted strings that still have no translation.

progress.py counts the gaps; this prints them, with their decoded Japanese and slot length, so they can be translated
the careful way: keep any leading control/prefix bytes, keep the terminator inside the slot.

    python -X utf8 tools/research/list_missing.py [--bank 25]
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert  # noqa: E402
import charmap_solved as pc  # noqa: E402

SCRIPT = ROOT / "script"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=lambda s: int(s, 0), default=None)
    args = ap.parse_args()

    done = {row[2] for row in insert.load_translations()}
    data = insert.ROM.read_bytes()
    missing = []
    for path in sorted(SCRIPT.glob("bank*.txt")):
        bank_file = path.stem
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            try:
                addr = int(parts[0], 16)
            except ValueError:
                continue
            if args.bank is not None and addr // 0x4000 != args.bank:
                continue
            if addr in done:
                continue
            raw, length = insert.string_at(data, addr)
            missing.append((addr, bank_file, length, pc.decode(raw, 0), raw.hex()))

    print(f"{len(missing)} untranslated string(s)")
    for addr, bank_file, length, jp, raw in missing:
        print(f"\n  {addr:#08X}  bank {addr // 0x4000}  slot {length} bytes  ({bank_file})")
        print(f"    JP : {jp!r}")
        print(f"    hex: {raw}")


if __name__ == "__main__":
    main()
