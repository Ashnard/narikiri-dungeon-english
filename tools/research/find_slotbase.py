"""find_slotbase.py: locate the tile-line-buffer base used for glyph placement.

The map shows glyph slots as sequential tile indices (E0, E1, E2 ... on line 1; F0 ... continuing on line 2), which means
the engine keeps a line buffer of tiles starting at a fixed base and assigns slot = base + column. Finding the constant
that produces 0xE0 pins down where the column advance is turned into a tile index - the exact spot a 4px or 5px advance
has to change.

    python -X utf8 tools/research/find_slotbase.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROM = ROOT / "build" / "topnd_en.gbc"

PATTERNS = {
    "LD A,0xE0 (3E E0)": bytes([0x3E, 0xE0]),
    "ADD A,0xE0 (C6 E0)": bytes([0xC6, 0xE0]),
    "LD C,0xE0 (0E E0)": bytes([0x0E, 0xE0]),
    "LD A,0x9F (3E 9F)": bytes([0x3E, 0x9F]),
    "ADD A,0x9F (C6 9F)": bytes([0xC6, 0x9F]),
}


def main():
    data = ROM.read_bytes()
    for name, pat in PATTERNS.items():
        hits, i = [], 0
        while True:
            i = data.find(pat, i)
            if i < 0:
                break
            hits.append(i)
            i += 1
        banks = {h // 0x4000 for h in hits}
        print(f"{name}: {len(hits)} hit(s) in bank(s) {sorted(banks)}")
        print("   ", [hex(h) for h in hits[:14]])


if __name__ == "__main__":
    main()
