"""font_dump.py: where the ASCII font lives in the ROM, and what a glyph looks like.

The English text is drawn from 8x8 tiles, so replacing the font means finding the sheet the game loads. This reads the
tiles actually on screen (so there is no guessing which tile is which letter), prints them as ASCII art, then searches
the ROM for the same 16 bytes - the hit is the sheet.

    python -X utf8 tools/research/font_dump.py
"""
import hashlib
from pathlib import Path

import nd

STATES = nd.ROOT / "work" / "states"
OUT = nd.ROOT / "work" / "font"
TEXT_ROWS = (14, 16)


def vram_bytes(pb):
    """VRAM, read the way docs/re/emulation.md and tools/research/glyphs3.py do (PyBoy's banked slices are broken)."""
    hi = pb.memory.__reduce__()[2][0].__reduce__()[2]
    lcd = [x for x in hi if type(x).__name__ == "LCD"][0]
    return bytes(lcd.__reduce__()[2][3])


def tile_bytes(pb, index):
    vram = vram_bytes(pb)
    base = (index % 0x180) * 16
    return vram[base:base + 16]


def art(data):
    """Render 16 bytes of 2bpp tile data as ASCII art ('.' off, '#' on)."""
    rows = []
    for y in range(8):
        lo, hi = data[y * 2], data[y * 2 + 1]
        line = "".join("#" if (lo >> (7 - x)) & 1 else
                       "+" if (hi >> (7 - x)) & 1 else "."
                       for x in range(8))
        rows.append(line)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rom = nd.ROOT / "build" / "topnd_en.gbc"
    rom_bytes = rom.read_bytes()
    pb = nd.new_emulator(rom)
    with open(STATES / "gameplay_en.state", "rb") as fh:
        pb.load_state(fh)
    nd.settle(pb, max_rounds=30)

    tm = pb.tilemap_background
    seen = {}
    for row in TEXT_ROWS:
        for col in range(2, 18):
            idx = tm.tile_identifier(col, row)
            if idx in (0x100, 0x00) or idx in seen:
                continue
            data = tile_bytes(pb, idx & 0xFF)
            hits = []
            i = rom_bytes.find(data)
            while i >= 0 and len(hits) < 4:
                hits.append(i)
                i = rom_bytes.find(data, i + 1)
            seen[idx] = (data, hits)
            print(f"tile {idx:#04x}  rom hits: {[hex(h) for h in hits]}")
            for line in art(data):
                print("     ", line)
    pb.stop(save=False)

    # summarise: are the hits on a regular stride? that is what a font sheet looks like
    offsets = sorted({h for _, hits in seen.values() for h in hits})
    if len(offsets) > 1:
        diffs = {b - a for a, b in zip(offsets, offsets[1:])}
        print("\nunique gaps between hits:", sorted(diffs)[:8])
    print(f"{len(seen)} distinct glyph tiles on the text row")


if __name__ == "__main__":
    main()
