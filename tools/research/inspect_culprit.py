#!/usr/bin/env python3
"""inspect_culprit.py: what is at 0x0A0000 in the original, and what did the build write there?

Bank 40 starts exactly at 0x0A0000, so a "string" beginning at the first byte of a bank is suspicious: it may be a data
structure that merely decodes as kana. Dumping the bytes before and after, in both ROMs, shows whether the region is a
text block or a table.

    python3 inspect_culprit.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import charmap_solved as pc  # noqa: E402
import insert  # noqa: E402

ORIGINAL = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"
ADDR = 0x0A0000


def show(tag, data):
    lo = ADDR - 32
    hi = ADDR + 64
    region = data[lo:hi]
    print(f"--- {tag} {lo:#08X}..{hi:#08X}")
    for off in range(0, len(region), 16):
        chunk = region[off:off + 16]
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"  {lo + off:#08X}  {chunk.hex():32}  |{ascii_part}|")
    raw = data[ADDR:ADDR + 40]
    end = raw.find(b"\x00")
    print(f"  string at {ADDR:#08X}: {raw[:end].hex()}  decoded {pc.decode(raw[:end], 0)!r}")


def main():
    show("ORIGINAL", ORIGINAL.read_bytes())
    show("BUILD", BUILD.read_bytes())

    # is the whole bank a text block, or does it contain long runs of non-text data?
    data = ORIGINAL.read_bytes()
    bank = data[0xA0000:0xA4000]
    zeros = bank.count(0)
    print(f"\nbank 40: {zeros} zero bytes of {len(bank)}; "
          f"{sum(1 for b in bank if 0x21 <= b <= 0x7E)} printable-ASCII bytes")


if __name__ == "__main__":
    main()
