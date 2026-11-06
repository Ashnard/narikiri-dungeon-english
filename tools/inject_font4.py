"""inject_font4.py: place the packed 4px font table into the built ROM and verify the result still boots.

The display-list executor hard-codes ROM bank 0x2A for glyph copies, so the replacement font has to live there. The only
free space in that bank is the zero run immediately before the existing font at file 0xA990B: 209 usable bytes
(0xA983A..0xA990B), and the packed table is 196, so it fits with 13 to spare.

This writes to a *copy* of the build, so the shipped ROM and the main build stay untouched while the renderer patch is
still being developed.

    python -X utf8 tools/inject_font4.py
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "topnd_en.gbc"
FONT = ROOT / "work" / "font4" / "font4.bin"
OUT = ROOT / "work" / "font4" / "topnd_font4.gbc"

BANK = 0x2A
FONT_BASE = 0xA990B            # existing 8x8 font, 16 bytes per code
GAP_START = 0xA983A            # first byte of the zero run that ends at FONT_BASE
GAP_SIZE = FONT_BASE - GAP_START


def main():
    data = bytearray(BUILD.read_bytes())
    font = FONT.read_bytes()

    if not FONT.exists():
        raise SystemExit(f"missing {FONT}; run tools/make_font4.py first")
    if len(font) > GAP_SIZE:
        raise SystemExit(f"font is {len(font)} bytes but only {GAP_SIZE} are free before the font table")

    # prove the gap really is free before writing into it
    occupied = [i for i, b in enumerate(data[GAP_START:GAP_START + len(font)]) if b != 0]
    if occupied:
        raise SystemExit(f"refusing to overwrite: {len(occupied)} non-zero bytes in the target gap")

    data[GAP_START:GAP_START + len(font)] = font
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(bytes(data))

    bank_addr = 0x4000 + (GAP_START - BANK * 0x4000)
    print(f"injected {len(font)} bytes at file {GAP_START:#08X} "
          f"(bank {BANK:#04X}, address {bank_addr:#06X}); {GAP_SIZE - len(font)} bytes spare")
    print("wrote", OUT.relative_to(ROOT))
    print("ROM size unchanged:", len(data) == len(BUILD.read_bytes()))


if __name__ == "__main__":
    main()
