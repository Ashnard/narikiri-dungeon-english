"""prefixes.py: show what precedes every "te ni iremashita" in the ROM.

The chest message prints the item name and then a tail. Searching for the obvious tails only found two addresses, and
neither is the one the chest uses, so this lists the 10 bytes before every occurrence of the verb. That exposes the
template variants, including any that carry a control code before the particle.

    python -X utf8 tools/research/prefixes.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"
VERB = bytes([0xC3, 0xC6, 0xB2, 0xDA, 0xCF, 0xBC, 0xC0])  # てにいれました


def main():
    data = ROM.read_bytes()
    build = BUILD.read_bytes()
    start = 0
    while True:
        idx = data.find(VERB, start)
        if idx < 0:
            break
        start = idx + 1
        pre = data[max(0, idx - 10):idx]
        lo = data.rfind(b"\x00", 0, idx) + 1
        still = build[lo:idx + len(VERB)] == data[lo:idx + len(VERB)]
        print(f"{idx:#08X} string {lo:#08X} bank {lo // 0x4000:2d} "
              f"{'JAPANESE' if still else 'english '}  before={pre.hex()}  "
              f"{pc.decode(pre, 0)!r}")


if __name__ == "__main__":
    main()
