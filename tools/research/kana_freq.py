"""kana_freq.py: settle the dakuten block order with byte frequency in text regions.

Japanese has a very lopsided dakuten distribution: が/で/じ/だ/ど/ば/ず are common, while ぱ/ぴ/ぷ/ぺ/ぽ/ぢ/づ are
rare. Counting the low-block bytes inside dialogue regions therefore identifies which codes are the rare handakuten
(ぱ行) and which are the common ば行 - without reading a single glyph.
"""
from collections import Counter
from pathlib import Path

import nd
import charmap_solved as cs

TEXT_BANKS = [0, 3, 4, 5, 9, 11, 29, 30, 33, 35, 36, 38, 39, 40, 42, 70, 79]
STANDARD = "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ"


def text_bytes(data):
    """Yield only bytes that sit inside high-Japanese-density strings (so binary code is excluded)."""
    out = []
    for bank in TEXT_BANKS:
        lo = bank * 0x4000
        hi = min(lo + 0x4000, len(data))
        start = None
        for i in range(lo, hi):
            b = data[i]
            if b == 0x00:
                if start is not None:
                    run = data[start:i]
                    jp = sum(1 for x in run if 0xB1 <= x <= 0xDD or 0x07 <= x <= 0x1F)
                    if jp >= len(run) * 0.6 and len(run) >= 3:
                        out.extend(run)
                start = None
            elif start is None:
                start = i
    return out


def main():
    data = nd.ROM.read_bytes()
    buf = text_bytes(data)
    counts = Counter(buf)
    total = len(buf)
    print(f"{total} bytes of pure dialogue sampled\n")
    print("low block 0x07..0x1F, by frequency (standard order shown for reference):")
    print(f"  {'code':5} {'count':>6} {'pct':>6}  standard-order kana")
    for i in range(0x07, 0x20):
        std = STANDARD[i - 0x07]
        n = counts[i]
        print(f"  {i:02X}    {n:6d} {100.0 * n / max(1, total):5.2f}%  {std}")

    print("\ncorrelation check: is the frequency ordering consistent with the standard order?")
    rare = set("ぱぴぷぺぽぢづ")
    for i in range(0x07, 0x20):
        kana = STANDARD[i - 0x07]
        tag = "RARE expected" if kana in rare else "common expected"
        n = counts[i]
        print(f"  {i:02X} {kana} {n:5d}  {tag}")

    # Which kana does ば-like frequency actually land on?
    common_sorted = [i for i, _ in counts.most_common(60) if 0x07 <= i <= 0x1F]
    print("\nmost frequent low-block codes in dialogue:", [f"{c:02X}" for c in common_sorted])


if __name__ == "__main__":
    main()
