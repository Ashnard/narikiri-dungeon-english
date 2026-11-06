"""sweep_banks.py: report every bank outside TEXT_BANKS that still contains prose.

The goal is that no in-game text is left untranslated, and banks 27/28 proved that TEXT_BANKS was incomplete. This walks
all 128 banks not already covered, counts strings that end in a Japanese verb ending (the prose marker that graphics never
carry), and prints the banks with at least a few, plus a sample line, so the real text islands stand out from noise.

    python -X utf8 tools/research/sweep_banks.py [--min 3]
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
MARKERS = ("です", "ます", "ました", "ません", "ください", "でしょう", "なさい", "ですか", "ですね", "でした")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=3)
    args = ap.parse_args()

    data = ROM.read_bytes()
    banks = len(data) // 0x4000
    covered = set(pc.TEXT_BANKS)

    for bank in range(banks):
        if bank in covered:
            continue
        lo, hi = bank * 0x4000, (bank + 1) * 0x4000
        found = []
        pos = lo
        while pos < hi:
            nxt = data.find(b"\x00", pos)
            if nxt < 0 or nxt >= hi:
                break
            run = data[pos:nxt]
            if 4 <= len(run) <= 260:
                text = pc.decode(run, 0)
                if any(m in text for m in MARKERS):
                    found.append((pos, text))
            pos = nxt + 1
        if len(found) >= args.min:
            sample = found[0]
            print(f"bank {bank:3d} ({bank * 0x4000:#08X}): {len(found):3d} prose strings")
            print(f"    first {sample[0]:#08X}: {sample[1][:64]!r}")


if __name__ == "__main__":
    main()
