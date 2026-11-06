"""prose_scan.py: find the text regions of banks that have no extract yet.

Banks 26, 27, 28, 31, 37 and 41 are absent from TEXT_BANKS, yet at least 27 and 28 plainly contain dialogue (the Arcana
card messages at 0x06CC2E and 0x071293). The proven way to bound a bank's text - used for banks 35, 42 and 79 - is a
prose-density scan: count strings that end in a Japanese verb ending (です/ます/ました/ません/ください/でしょう/なさい)
per window. Graphics never carry those endings.

This slides a window over each bank and reports the windows with the highest prose density, plus samples, so the real
bounds can be written into TEXT_REGIONS.

    python -X utf8 tools/research/prose_scan.py --banks 26 27 28 31 37 41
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
    ap.add_argument("--banks", type=int, nargs="+", default=[26, 27, 28, 31, 37, 41])
    ap.add_argument("--window", type=lambda s: int(s, 0), default=0x400)
    args = ap.parse_args()

    data = ROM.read_bytes()
    for bank in args.banks:
        lo = bank * 0x4000
        hi = lo + 0x4000
        windows = {}
        samples = {}
        pos = lo
        while pos < hi:
            nxt = data.find(b"\x00", pos)
            if nxt < 0 or nxt >= hi:
                break
            run = data[pos:nxt]
            if 4 <= len(run) <= 260:
                text = pc.decode(run, 0)
                if any(m in text for m in MARKERS):
                    w = (pos - lo) // args.window
                    windows[w] = windows.get(w, 0) + 1
                    samples.setdefault(w, []).append((pos, len(run), text))
            pos = nxt + 1

        total = sum(windows.values())
        print(f"\n=== bank {bank}: {total} prose strings")
        for w in sorted(windows):
            start = lo + w * args.window
            print(f"  window {start:#08X}-{start + args.window - 1:#08X}: {windows[w]}")
        for w in sorted(samples)[:3]:
            for addr, ln, text in samples[w][:2]:
                print(f"    e.g. {addr:#08X} {ln:3d} {text[:64]!r}")


if __name__ == "__main__":
    main()
