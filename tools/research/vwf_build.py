"""vwf_build.py: assemble the blitter and build a TEST ROM (never the build).

What goes in, all from one place:

  bank 0x80  0x4000  blitter code (tools/asm_blitter.py)
             0x4200  advance per glyph, 256 bytes indexed by character code
             0x4300  glyph bitmaps, 256 x 8 bytes indexed by code*8
  bank 0     0x3F1F  8-byte stub: select bank 0x80, jump to the code
             0x15F8  JP 0x3F1F  (replaces the executor's bank select)
  header     0x0148  ROM size 0x07 (4 MB), checksum recomputed

The ROM is grown to 4 MB with zero banks - proven behaviour-preserving by
tools/research/font_bank_test.py.

    python -X utf8 tools/research/vwf_build.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import asm_blitter                      # noqa: E402
import make_font_vwf as mf              # noqa: E402
from PIL import ImageFont               # noqa: E402

BASE_ROM = ROOT / "build" / "topnd_en.gbc"
OUT = ROOT / "work" / "vwf"
BANK = 0x80
EXECUTOR = 0x15F8
NEW_BANK_CPU = 0x4000                   # bank 0x80 maps here


def font_tables() -> tuple[bytes, bytes, str]:
    """advances[256], glyphs[256*8], charset - indexed by character code so the blitter needs no lookup."""
    fnt = ImageFont.truetype(str(mf.FONTS / mf.FONT_FILE), mf.SIZE)
    cs = mf.charset()
    adv = bytearray(256)
    gly = bytearray(256 * 8)
    for ch in cs:
        code = ord(ch)
        adv[code] = max(1, round(fnt.getlength(ch)))
        gly[code * 8:(code + 1) * 8] = bytes(mf.glyph_bits(fnt, ch))
    adv[0x20] = max(2, adv[0x20])       # a space must have width even if the font disagrees
    return bytes(adv), bytes(gly), cs


def build(no_copy: bool = False, out_name: str = "vwf_test.gbc", null: bool = False) -> Path:
    rom = bytearray(BASE_ROM.read_bytes())
    assert len(rom) == 0x200000, f"expected a 2 MB base, got {len(rom):#x}"
    asm = asm_blitter.build(no_copy=no_copy, null=null)
    code = asm.bytes()
    adv, gly, cs = font_tables()

    rom += b"\x00" * (0x400000 - len(rom))          # 4 MB = 256 banks
    bank_off = BANK * 0x4000
    rom[bank_off:bank_off + len(code)] = code
    rom[bank_off + 0x200:bank_off + 0x300] = adv
    rom[bank_off + 0x300:bank_off + 0xB00] = gly

    # the bank-0 stubs must sit on zeros (each in its own free run)
    for addr, blob in asm_blitter.stub():
        if any(rom[addr:addr + len(blob)]):
            raise SystemExit(f"stub target {addr:#06X} is not free")
        rom[addr:addr + len(blob)] = blob

    # executor entry -> stub
    rom[EXECUTOR] = 0xC3                                   # JP
    rom[EXECUTOR + 1] = asm_blitter.STUB & 0xFF
    rom[EXECUTOR + 2] = asm_blitter.STUB >> 8

    rom[0x148] = 0x07                                      # 256 banks
    chk = 0
    for i in range(0x134, 0x14D):
        chk = (chk - rom[i] - 1) & 0xFF
    rom[0x14D] = chk

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / out_name
    path.write_bytes(bytes(rom))
    ram = path.with_suffix(".gbc.ram")
    if ram.exists():
        ram.unlink()                                       # no battery save: boot to a new game
    print(f"code {len(code)} B, advances 256 B, glyphs 2048 B, charset {len(cs)}")
    print(f"wrote {path.relative_to(ROOT)} ({len(rom) // 1024} KB)")
    return path


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--no-copy", action="store_true", help="compose only, no VRAM traffic (timing diagnostic)")
    ap.add_argument("--out", default="vwf_test.gbc")
    args = ap.parse_args()
    build(no_copy=args.no_copy, out_name=args.out)
    sys.exit(0)
