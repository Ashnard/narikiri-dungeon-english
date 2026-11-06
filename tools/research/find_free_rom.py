"""find_free_rom.py: locate usable free space anywhere in the ROM.

free_space.py only looks at bank 0 (which is full). A 4px font table plus a composition routine needs roughly 1KB, so this
scans every bank for long runs of filler, which is what an unused region looks like in this cartridge.

    python -X utf8 tools/research/find_free_rom.py [--min 512]
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

FILLERS = (0x00, 0xFF)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=512)
    ap.add_argument("--limit", type=int, default=20)
    args = ap.parse_args()

    data = nd.ROM.read_bytes()
    runs = []
    for filler in FILLERS:
        i = 0
        while i < len(data):
            if data[i] == filler:
                j = i
                while j < len(data) and data[j] == filler:
                    j += 1
                if j - i >= args.min:
                    runs.append((j - i, i, filler))
                i = j
            else:
                i += 1
    runs.sort(reverse=True)
    print(f"runs of >= {args.min} bytes of filler: {len(runs)}")
    shown = 0
    for length, start, filler in runs:
        bank = start // 0x4000
        # only the tail of a bank is safe if the run crosses a boundary; report where it sits
        print(f"  {length:6d} bytes at {start:#08X} (bank {bank:3d}, offset {start % 0x4000:#06X}, "
              f"filler {filler:#04X})")
        shown += 1
        if shown >= args.limit:
            break


if __name__ == "__main__":
    main()
