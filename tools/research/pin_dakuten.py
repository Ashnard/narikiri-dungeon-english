"""pin_dakuten.py: fix the hiragana dakuten block by reading it out of real words.

The decoded text shows "ことぱ" where Japanese requires "ことば" (ことば = "a word"). That means the dakuten block in
the table is shifted by one against the ROM. Rather than trust either reading, search the ROM for words whose kana
are already verified and read the dakuten code off the next byte:

    あたえることば  = B1 C0 B4 D9 BA C4 ?     -> ? is ば
    なにもない       = already verified kana, no dakuten
"""
from pathlib import Path

import nd

B1 = bytes  # noqa: N816


def find(data, pat, limit=6):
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

    # Verified kana: あ=B1 い=B2 う=B3 え=B4 お=B5 か=B6 き=B7 く=B8 け=B9 こ=BA さ=BB し=BC す=BD せ=BE そ=BF
    # た=C0 .. と=C4 な=C5 に=C6 .. の=C9 は=CA .. ま=CF .. め=D2 .. ら=D7 .. る=D9 .. わ=DC
    probes = {
        "あたえることば": bytes([0xB1, 0xC0, 0xB4, 0xD9, 0xBA, 0xC4]),
        "こたえるわい": bytes([0xBA, 0xC0, 0xB4, 0xD9, 0xDC, 0xB2]),
        "かんがえて": bytes([0xB6, 0xDD, 0x07, 0xB4, 0xC3]),
        "はなを": bytes([0xCA, 0xC5, 0xA6]),
    }
    for label, pat in probes.items():
        hits = find(data, pat)
        print(f"{label} {pat.hex()}: {len(hits)} hits")
        for h in hits[:4]:
            nxt = data[h + len(pat):h + len(pat) + 3]
            print(f"   @{h:#07X} next bytes: {nxt.hex()}")

    # ば is the byte after こと in ことば; collect all distinct values so the answer is unambiguous.
    from collections import Counter
    tail = Counter()
    for h in find(data, bytes([0xBA, 0xC4]), limit=400):
        nxt = data[h + 2]
        if nxt < 0x20:
            tail[nxt] += 1
    print("\nbyte after こと (low block candidates), most common:")
    for b, n in tail.most_common(10):
        print(f"   {b:02X}: {n}")


if __name__ == "__main__":
    main()
