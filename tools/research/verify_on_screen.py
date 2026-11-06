"""verify_on_screen.py: prove the table against text read off the SCREEN, not off the ROM.

The prologue's first page was transcribed from a rendered frame in an earlier session, before any character table
existed (docs/re/font.md):
    ・・・子供には、おおきな
    かわのうせいが あります。
That transcription owes nothing to the table. If the table is right, the ROM must contain those exact characters,
at the codes the table predicts - 子=E3 供=E4 に=C6 は=CA お=B5 き=B7 な=C5 か=B6 わ=DC の=C9 う=B3 せ=BE い=B2
が=07 あ=B1 り=D8 ま=CF す=BD.

This is the strongest available check: two independent sources (pixels on screen vs bytes in ROM) must agree.
"""
from pathlib import Path

import nd
import charmap_solved as cs

OUT = nd.ROOT / "work" / "verify"
OUT.mkdir(parents=True, exist_ok=True)


def find(data, pat, limit=8):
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

    # 子供には = E3 E4 C6 CA   (子/供 from frame glyphs; に/は from the hiragana run)
    pat = bytes([0xE3, 0xE4, 0xC6, 0xCA])
    hits = find(data, pat)
    print(f"子供には pattern {pat.hex()}: {len(hits)} hits", [hex(h) for h in hits])

    for h in hits[:6]:
        lo = max(0, h - 12)
        run = data[lo:h + 40]
        print(f"\n@{h:#07X} context bytes: {run.hex()}")
        print(f"          decoded: {cs.decode(run, 0)!r}")

    # Also search the second line: かわのうせいが あります
    pat2 = bytes([0xB6, 0xDC, 0xC9, 0xB3, 0xBE, 0xB2, 0x07])
    hits2 = find(data, pat2)
    print(f"\nかわのうせいが {pat2.hex()}: {len(hits2)} hits", [hex(x) for x in hits2])
    for h in hits2[:4]:
        lo = max(0, h - 8)
        print(f"  @{h:#07X}: {data[lo:h + 30].hex()}  ->  {cs.decode(data, lo)!r}")

    (OUT / "screen_check.txt").write_text(
        f"ぢ供には hits: {[hex(h) for h in hits]}\nかわのうせいが hits: {[hex(h) for h in hits2]}\n",
        encoding="utf-8")


if __name__ == "__main__":
    main()
