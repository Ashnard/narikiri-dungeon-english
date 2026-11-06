"""calibrate_small.py: pin っ ゃ ゅ ょ and confirm the ぱ行/ば行 order, from unambiguous words.

Evidence already gathered
  * ことば  = BA C4 0x1B  -> ば = 0x1B        (my earlier glyph reading said ぱ - it was wrong)
  * ばんぶつ = 0x1B 0x1D ...  -> ぶ = 0x1D    so the ば行 is 0x1B..0x1F, the ぱ行 0x16..0x1A
  * じゃよ  = 0x0D 0xAC ...   -> ゃ = 0xAC
  * きゅう    used 0xAD       -> ゅ = 0xAD

Here the ょ and っ codes are derived by the same "known word, one gap" method, and the ば行/ぱ行 order is
cross-checked by frequency (ば is far more common than ぱ in Japanese).
"""
from collections import Counter
from pathlib import Path

import nd

# Anchors verified by many strings already.
A = {"あ": 0xB1, "い": 0xB2, "う": 0xB3, "え": 0xB4, "お": 0xB5, "か": 0xB6, "き": 0xB7, "く": 0xB8,
     "け": 0xB9, "こ": 0xBA, "さ": 0xBB, "し": 0xBC, "す": 0xBD, "せ": 0xBE, "そ": 0xBF, "た": 0xC0,
     "て": 0xC3, "と": 0xC4, "な": 0xC5, "に": 0xC6, "の": 0xC9, "は": 0xCA, "ま": 0xCF, "め": 0xD2,
     "も": 0xD3, "や": 0xD4, "ゆ": 0xD5, "よ": 0xD6, "ら": 0xD7, "り": 0xD8, "る": 0xD9,
     "れ": 0xDA, "ろ": 0xDB, "わ": 0xDC, "ん": 0xDD}


def b(*chars):
    return bytes(A[c] for c in chars)


GAP = 0x3F  # placeholder byte, replaced by a wildcard scan


def scan(data, pre, suf, cands):
    counts = Counter()
    s = 0
    while True:
        o = data.find(pre, s)
        if o < 0:
            break
        p = o + len(pre)
        if p + 1 + len(suf) <= len(data) and data[p + 1:p + 1 + len(suf)] == suf:
            if data[p] in cands:
                counts[data[p]] += 1
        s = o + 1
    return counts


def main():
    data = nd.ROM.read_bytes()
    lows = set(range(0x00, 0x20)) | set(range(0xA7, 0xB1))

    probes = [
        ("ょ in きょう (today)", b("き"), b("う"), lows),
        ("ょ in じょう (status-)", b("し"), b("う"), lows),
        ("っ in まって", b("ま"), b("て"), lows),
        ("ゃ in じゃ", bytes([0x0D]), b("よ"), lows),
        ("ゅ in きゅう", b("き"), b("う"), lows),
        ("ば in ことば", b("こ", "と"), bytes([0x02]), lows),
    ]
    for label, pre, suf, cands in probes:
        if not pre:
            continue
        counts = scan(data, pre, suf, cands)
        print(f"{label:26s} -> {[(f'{c:02X}', n) for c, n in counts.most_common(5)]}")

    # frequency inside dialogue decides ば行 vs ぱ行 direction
    import kana_freq
    buf = kana_freq.text_bytes(data)
    cnt = Counter(buf)
    print("\nlow-block frequencies (ぱ行 should be much rarer than ば行):")
    for i in range(0x16, 0x20):
        print(f"  {i:02X}: {cnt[i]:5d}")
    print("\nA-side (0x07-0x15):")
    for i in range(0x07, 0x16):
        print(f"  {i:02X}: {cnt[i]:5d}")


if __name__ == "__main__":
    main()
