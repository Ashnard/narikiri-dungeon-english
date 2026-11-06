"""find_width_table.py: look for a per-character glyph-width table.

If the engine can advance 16 px for a Japanese glyph and 8 px for an ASCII one, it must consult something per character
- most likely a 256-byte table indexed by code, holding 1 for single width and 2 for double. That would mean variable
width already exists and only the values need changing, which is a far smaller job than writing a renderer.

The test is shaped by what we know: entries for 'A'-'Z' (0x41-0x5A) should be single width, entries for kana (0x74+)
double. Scans every 256-byte aligned window of the ROM and scores the match.

    python -X utf8 tools/research/find_width_table.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import nd  # noqa: E402


def main():
    data = nd.ROM.read_bytes()
    best = []
    # the table need not be 256-aligned, but it usually is; try every 0x100 boundary first
    for off in range(0, len(data) - 256, 0x100):
        block = data[off:off + 256]
        if max(block) > 4:
            continue
        ascii_single = sum(1 for c in range(0x41, 0x5B) if block[c] == 1)
        kana_double = sum(1 for c in range(0x74, 0x100) if block[c] == 2)
        if ascii_single >= 20 and kana_double >= 100:
            best.append((ascii_single + kana_double, off, ascii_single, kana_double, block))
    best.sort(key=lambda t: -t[0])
    print(f"{len(best)} candidate table(s)")
    for score, off, a, k, block in best[:8]:
        print(f"   {off:06X} bank {off // 0x4000:3d}  A-Z single={a}  kana double={k}  score={score}")
        print(f"      first 96 entries: {list(block[:96])}")
        print(f"      kana window     : {list(block[0x74:0x94])}")

    # also report where the digit/space entries sit in the best candidate
    if best:
        _, off, _, _, block = best[0]
        print("\nbest candidate: code -> width for a few codes")
        for ch in " A0Z!":
            print(f"   {ch!r} = {block[ord(ch)]}")


if __name__ == "__main__":
    main()
