#!/usr/bin/env python3
"""show_pages.py: print a slot's Japanese split on its page breaks, to translate page by page.

The engine wraps at 16 glyphs per line, two lines per page, and 0x02 starts a new page. Seeing the original split shows
where the author intended breaks, which is the safest basis for an English equivalent of the same length.

    python3 show_pages.py 0x0928E7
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
    addr = int(sys.argv[1], 0)
    raw, length = insert.string_at(data, addr)
    print(f"{addr:#08X}: slot {length} bytes, {len(raw)} used")
    pages = raw.split(b"\x02")
    for i, page in enumerate(pages, 1):
        text = pc.decode(page, 0)
        print(f"  page {i} ({len(page)} bytes): {text!r}")
    print(f"  page count: {len(pages)} (0x02 separators: {raw.count(0x02)})")


if __name__ == "__main__":
    main()
