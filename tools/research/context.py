#!/usr/bin/env python3
"""context.py: show the bytes around an address, to check whether a slot really starts there.

The two "card obtained" slots decode as "...ドを、てにいれました" - beginning mid-word - so the extractor may have picked
up a tail rather than the start of the line. Dumping the neighbourhood settles it before anything is written.

    python3 context.py 0x07BDE0 0x0ABE0F 0x0928E7
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import insert  # noqa: E402
import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"


def main():
    data = ROM.read_bytes()
    for arg in sys.argv[1:]:
        addr = int(arg, 0)
        lo = addr - 16
        print(f"\n=== {addr:#08X} (bank {addr // 0x4000})")
        for off in range(0, 48, 16):
            start = lo + off
            chunk = data[start:start + 16]
            mark = "  <-- slot start" if start <= addr < start + 16 else ""
            print(f"  {start:#08X}  {chunk.hex():32}{mark}")
        # where does the PREVIOUS string (before this one) end?
        prev_end = data.rfind(b"\x00", 0, addr)
        print(f"  previous 0x00 at {prev_end:#08X}; bytes from there:")
        seg = data[prev_end + 1:addr + 8]
        print(f"    {seg.hex()}")
        print(f"    decoded {pc.decode(seg, 0)!r}")


if __name__ == "__main__":
    main()
