"""find_codetable.py: locate the code -> glyph-index table.

Two facts drive the search:
  * ASCII codes 0x20..0x7E are identity characters, and the font sheet has Latin glyphs in one block;
  * so a 256-entry table mapping code -> sheet index must contain a *run of 95 consecutively increasing bytes*
    somewhere near offset 0x20.

Finding that run fixes the table's base address, and then table[code] for every code gives the sheet index whose
glyph (already rendered from 0xA9D0B) is the character for that code.
"""
from pathlib import Path

import nd

OUT = nd.ROOT / "work" / "fonthunt"
OUT.mkdir(parents=True, exist_ok=True)


def increasing_runs(data, minlen=90):
    """Yield (start, length) of runs where data[i+1] == data[i] + 1."""
    runs = []
    i = 0
    n = len(data)
    while i < n - 1:
        j = i
        while j < n - 1 and data[j + 1] == (data[j] + 1) & 0xFF:
            j += 1
        if j - i + 1 >= minlen:
            runs.append((i, j - i + 1))
        i = j + 1 if j > i else i + 1
    return runs


def main():
    data = nd.ROM.read_bytes()
    runs = increasing_runs(data, 90)
    print(f"{len(runs)} runs of >=90 consecutive increasing bytes")
    for start, length in runs[:40]:
        bank = start // 0x4000
        print(f"  {start:#07X} len {length:4d} first={data[start]:02X} bank={bank}")
        # candidate table base if this run is the ASCII 0x20..0x7E block
        base = start - 0x20
        if base >= 0:
            print(f"     if this is codes 0x20..0x7E, table base = {base:#07X}")
            preview = data[base:base + 0x40]
            print(f"     table[0x00..0x3F]: {' '.join(f'{c:02X}' for c in preview)}")
            print(f"     chars             : {''.join(chr(c + 0x0D) if 0x0D <= c < 0x20 else '.' for c in preview)}")
    (OUT / "runs.txt").write_text("\n".join(f"{s:#07X} {n}" for s, n in runs), encoding="utf-8")


if __name__ == "__main__":
    main()
