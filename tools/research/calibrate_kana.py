"""calibrate_kana.py: derive the ambiguous kana codes from unambiguous Japanese words, not from glyph shapes.

Reading 8x8 glyphs by eye produced real errors (ば came out as ぱ, ゃ as ゅ). This derives them from data instead:
for a word whose other characters are all verified, search the ROM for `prefix ? suffix` and report which byte
values actually occur in the gap. The byte that occurs (and occurs *only* where the word makes sense) is the answer.

Only codes already proven by many strings are used as anchors:
    あB1 いB2 うB3 えB4 おB5 かB6 きB7 くB8 けB9 こBA さBB しBC すBD せBE そBF
    たC0 ちC1 つC2 てC3 とC4 なC5 にC6 ぬC7 ねC8 のC9 はCA ひCB ふCC へCD ほCE
    まCF みD0 むD1 めD2 もD3 やD4 ゆD5 よD6 らD7 りD8 るD9 れDA ろDB わDC んDD
"""
from collections import Counter
from pathlib import Path

import nd

# (label, prefix bytes, suffix bytes) with exactly one unknown byte between them.
PROBES = [
    ("が  in ありがとう", bytes([0xB1, 0xD8]), bytes([0xC4, 0xB3])),
    ("ば  in ことば", bytes([0xBA, 0xC4]), bytes([0x02])),
    ("で  in それでは", bytes([0xBF, 0xDA]), bytes([0xCA])),
    ("だ  in まだまだ", bytes([0xCF]), bytes([0xCF])),
    ("ど  in どこ", bytes([]), bytes([0xBA])),
    ("ず  in まず", bytes([0xCF]), bytes([0x02])),
    ("げ  in げんき", bytes([]), bytes([0xDD, 0xB7])),
    ("ご  in ございます", bytes([0xBA]), bytes([0xB1, 0xB2, 0xCF, 0xBD])),
    ("じ  in じぶん", bytes([]), bytes([0xB8, 0xDD])),
    ("ぞ  in ぞく", bytes([]), bytes([0xB8])),
    ("び  in びょういん", bytes([]), bytes([0xD6, 0xB3, 0xB2, 0xDD])),
    ("ぶ  in ぶん", bytes([]), bytes([0xDD])),
    ("べ  in べんきょう", bytes([]), bytes([0xDD, 0xB7, 0xD6, 0xB3])),
    ("ぼ  in ぼう", bytes([]), bytes([0xB3])),
    ("ぱ  in ぱん", bytes([]), bytes([0xDD])),
    ("ぽ  in ぽいんと", bytes([]), bytes([0xB2, 0xDD, 0xC4])),
]


def scan(data, prefix, suffix):
    """Count the byte values found in the gap between prefix and suffix."""
    counts = Counter()
    if prefix:
        starts, s = [], 0
        while len(starts) < 3000:
            o = data.find(prefix, s)
            if o < 0:
                break
            starts.append(o + len(prefix))
            s = o + 1
    else:
        starts = range(0, len(data) - 3)
    for pos in starts:
        if pos + 1 + len(suffix) > len(data):
            continue
        b = data[pos]
        if data[pos + 1:pos + 1 + len(suffix)] == suffix:
            counts[b] += 1
    return counts


def main():
    data = nd.ROM.read_bytes()
    print("candidate byte for each dakuten kana (top 3 by occurrence):\n")
    results = {}
    for label, pre, suf in PROBES:
        counts = scan(data, pre, suf)
        top = counts.most_common(3)
        results[label] = top
        print(f"{label:22s} {top}")

    print("\n--- proposed assignments (byte -> kana) ---")
    for label, top in results.items():
        if top:
            kana = label.split()[0]
            print(f"  {top[0][0]:02X} = {kana}   (from {label.strip()}, {top[0][1]} occurrences)")


if __name__ == "__main__":
    main()
