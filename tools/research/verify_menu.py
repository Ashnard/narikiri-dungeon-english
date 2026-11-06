"""verify_menu.py: check the table against the START MENU, transcribed from a frame.

On screen (docs/re/font.md) the start menu reads さいしょからはじめる. The table predicts
    さ=BB い=B2 し=BC ょ=? か=B6 ら=D7 は=CA じ=0D め=D2 る=D9
so the byte run for "しょから" is BC ? B6 D7 and for "はじめる" is CA 0D D2 D9. Both are searchable without knowing
ょ, and finding the second one fixes ょ by elimination.
"""
from pathlib import Path

import nd
import charmap_solved as cs


def find(data, pat, limit=10):
    hits, s = [], 0
    while len(hits) < limit:
        o = data.find(pat, s)
        if o < 0:
            break
        hits.append(o)
        s = o + 1
    return hits


def main():
    data = nd.ROM.read_bytes()

    tests = {
        "はじめる (CA 0D D2 D9)": bytes([0xCA, 0x0D, 0xD2, 0xD9]),
        "ください (C5 B6 B2)": bytes([0xC5, 0xB6, 0xB2]),
        "ません (CF BE DD)": bytes([0xCF, 0xBE, 0xDD]),
        "おねがい (B5 C8 07 B2)": bytes([0xB5, 0xC8, 0x07, 0xB2]),
        "しょから (BC ? B6 D7)": bytes([0xBC, 0xB6, 0xD7]),
    }
    for label, pat in tests.items():
        hits = find(data, pat)
        print(f"{label}: {len(hits)} hits", [hex(h) for h in hits[:6]])
        for h in hits[:3]:
            lo = max(0, h - 10)
            print(f"    @{h:#07X}: {data[lo:h + 24].hex()}")
            print(f"              {cs.decode(data, lo)!r}")

    # Any byte X such that BC X B6 D7 exists => X is ょ
    print("\nsearching for しょから with each candidate for ょ:")
    for cand in [0xA7, 0xA8, 0xA9, 0xAA, 0xAB]:
        hits = find(data, bytes([0xBC, cand, 0xB6, 0xD7]))
        print(f"  ょ={cand:02X}: {len(hits)} hits", [hex(h) for h in hits[:4]])
        for h in hits[:2]:
            print(f"     {cs.decode(data, max(0, h - 10))!r}")


if __name__ == "__main__":
    main()
