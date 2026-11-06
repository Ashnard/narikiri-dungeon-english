"""prologue_verify.py: the decisive charmap test.

Chain of reasoning now verified from the rendered ROM font sheet (work/fonthunt/slice_*.png):
    code = sheet_index + 0x40        (index 0x01 draws 'A' = code 0x41; index 0x71 draws あ = code 0xB1 ...)
    、=0xA5 ・=0xA6 あ=0xB1 お=0xB5 か=0xB6 き=0xB7 な=0xC5 に=0xC6 は=0xCA 子=0xE3

So the prologue's first line - ・・・子供には、おおきな, read off the frame - must be stored as
    A6 A6 A6 E3 ?? C6 CA A5 B5 B5 B7 C5
Searching the ROM for that byte pattern is an independent confirmation of the whole table: the pattern was derived
from glyph pictures, not from the text.
"""
from pathlib import Path

import nd

OUT = nd.ROOT / "work" / "fonthunt"
OUT.mkdir(parents=True, exist_ok=True)

PATTERN = bytes([0xA6, 0xA6, 0xA6, 0xE3])          # ・・・子
FULL = bytes([0xA6, 0xA6, 0xA6, 0xE3, None or 0xE4, 0xC6, 0xCA, 0xA5, 0xB5, 0xB5, 0xB7, 0xC5])


def find(data, pat, limit=20):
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
    print("searching for ・・・子 prefix:", PATTERN.hex())
    hits = find(data, PATTERN)
    print(f"  {len(hits)} hits", [hex(h) for h in hits])
    for h in hits[:10]:
        ctx = data[max(0, h - 8):h + 28]
        print(f"  @{h:#07X}: {ctx.hex()}")

    print("\nsearching for the full 12-glyph line (with E4 in the 供 slot):")
    full_hits = find(data, FULL)
    print(f"  {len(full_hits)} hits", [hex(h) for h in full_hits])
    for h in full_hits[:5]:
        print(f"  @{h:#07X}: {data[h:h + 32].hex()}")

    # Also try the line with a 0x0D break after it, since pages hold two lines.
    print("\nsearching for the first 6 glyphs ・・・子供に:", end=" ")
    six = bytes([0xA6, 0xA6, 0xA6, 0xE3, 0xE4, 0xC6])
    h6 = find(data, six)
    print(f"{len(h6)} hits", [hex(x) for x in h6])
    for h in h6[:5]:
        print(f"  @{h:#07X}: {data[h:h + 40].hex()}")
    (OUT / "prologue_hits.txt").write_text(
        "\n".join(f"{h:#07X}" for h in hits), encoding="utf-8")


if __name__ == "__main__":
    main()
