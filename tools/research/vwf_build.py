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


def font_tables(font_file: str = mf.FONT_FILE, size: int = mf.SIZE) -> tuple[bytes, bytes, str]:
    """Compact tables indexed by (code - 0x20): advances[0x60], glyphs[0x60*8]."""
    fnt = ImageFont.truetype(str(mf.FONTS / font_file), size)
    cs = mf.charset()
    adv = bytearray(0x60)
    gly = bytearray(0x60 * 8)
    for ch in cs:
        code = ord(ch)
        if not 0x20 <= code < 0x80:
            continue
        i = code - 0x20
        adv[i] = max(1, round(fnt.getlength(ch)))
        gly[i * 8:(i + 1) * 8] = bytes(mf.glyph_bits(fnt, ch))
    adv[0x20 - 0x20] = max(2, adv[0])        # a space must have width even if the font disagrees
    return bytes(adv), bytes(gly), cs


EXECUTOR = 0x15F8           # bank 0: the display-list executor's entry
BUILDER = 0x14086           # bank 5: `CALL 0x163D`, the per-character fetch in the builder
COMPOSE_STUB = 0x3FA0

def build(no_copy: bool = False, out_name: str = "vwf_test.gbc", null: bool = False,
          builder: bool = True, font_file: str = mf.FONT_FILE, size: int = mf.SIZE,
          density: bool = False) -> Path:
    """density=True drives the tile slot and column from the pen instead of from the character count, so a line
    holds ~32 characters in 16 cells (verified geometrically, but the per-cell tile mapping still mis-verifies),
    instead of 16 characters that fill only half the box."""
    rom = bytearray(BASE_ROM.read_bytes())
    assert len(rom) == 0x200000, f"expected a 2 MB base, got {len(rom):#x}"
    executor = asm_blitter.build_executor()
    compose = asm_blitter.build_compose()
    advance = asm_blitter.build_advance()
    adv, gly, cs = font_tables(font_file, size)

    # the executor lives in bank 6's zero tail, the compose and its tables in bank 5's: both inside the 2 MB
    # image, because the release is an IPS patch and IPS cannot grow the file
    ex_off = asm_blitter.EXEC_BANK * 0x4000 + (asm_blitter.EXEC_BASE - 0x4000)
    if any(rom[ex_off:ex_off + len(executor.code)]):
        raise SystemExit(f"executor target {asm_blitter.EXEC_BASE:#06X} in bank {asm_blitter.EXEC_BANK} is not free")
    rom[ex_off:ex_off + len(executor.code)] = executor.bytes()

    # compose + its tables live in bank 5, the builder's own bank (CPU 0x7AF5 -> file 0x17AF5)
    b5 = 5 * 0x4000
    comp_off = b5 + (asm_blitter.COMPOSE_BASE - 0x4000)
    adv_off = b5 + (asm_blitter.ADV_BASE - 0x4000)
    gly_off = b5 + (asm_blitter.GLYPH_BASE - 0x4000)
    cell_off = b5 + (asm_blitter.ADVANCE_BASE - 0x4000)
    rom[comp_off:comp_off + len(compose.code)] = compose.bytes()
    rom[adv_off:adv_off + 0x60] = adv
    rom[gly_off:gly_off + 0x300] = gly
    rom[cell_off:cell_off + len(advance.code)] = advance.bytes()

    # the bank-0 stubs must sit on zeros (each in its own free run)
    for addr, blob in asm_blitter.stub():
        if any(rom[addr:addr + len(blob)]):
            raise SystemExit(f"stub target {addr:#06X} is not free")
        rom[addr:addr + len(blob)] = blob

    # builder: CALL 0x163D -> the compose routine in bank 5 (same bank, no switch)
    if builder:
        if rom[BUILDER:BUILDER + 3] != bytes([0xCD, 0x3D, 0x16]):
            raise SystemExit(f"builder hook site {BUILDER:#06X} does not hold CALL 0x163D")
        rom[BUILDER] = 0xCD
        rom[BUILDER + 1] = asm_blitter.COMPOSE_BASE & 0xFF
        rom[BUILDER + 2] = asm_blitter.COMPOSE_BASE >> 8

    # density: let the pen, not the character count, advance the tile slot and column
    if density:
        slot_inc = bytes([0x3C, 0xEA, 0x00, 0xC7])          # INC A ; LD (0xC700),A  - the engine's per-char slot++
        if rom[0x140F3:0x140F7] != slot_inc:
            raise SystemExit(f"slot increment at 0x140F3 expected {slot_inc.hex()}, "
                             f"found {rom[0x140F3:0x140F7].hex()}")
        rom[0x140F3:0x140F7] = b"\x00\x00\x00\x00"           # replaced by the pen-driven advance
        col_inc = bytes([0x21, 0x05, 0xC7, 0x34])           # LD HL,0xC705 ; INC (HL)  - the per-char column++
        if rom[0x140FF:0x14103] != col_inc:
            raise SystemExit(f"column increment at 0x140FF expected {col_inc.hex()}, "
                             f"found {rom[0x140FF:0x14103].hex()}")
        rom[0x140FF] = 0xCD                                  # CALL advance
        rom[0x14100] = asm_blitter.ADVANCE_BASE & 0xFF
        rom[0x14101] = asm_blitter.ADVANCE_BASE >> 8
        rom[0x14102] = 0x00
        # punctuation may overhang one column in the original; with pixels that would reach a 17th cell, which is
        # outside the 16-cell bitmap, so punctuation wraps like everything else
        if rom[0x140AB] != 0x11:
            raise SystemExit(f"overhang constant at 0x140AB expected 0x11, found {rom[0x140AB]:#04x}")
        rom[0x140AB] = 0x10

    # executor entry -> stub
    rom[EXECUTOR] = 0xC3                                   # JP
    rom[EXECUTOR + 1] = asm_blitter.STUB & 0xFF
    rom[EXECUTOR + 2] = asm_blitter.STUB >> 8

    # the image stays 2 MB: no header size change, just the checksum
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
    print(f"executor {len(executor.code)} B at bank {asm_blitter.EXEC_BANK}:{asm_blitter.EXEC_BASE:#06X}, "
          f"compose {len(compose.code)} B at {asm_blitter.COMPOSE_BASE:#06X}, "
          f"advances 96 B, glyphs {len(gly)} B, charset {len(cs)}")
    print(f"wrote {path.relative_to(ROOT)} ({len(rom) // 1024} KB)")
    return path


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--no-copy", action="store_true", help="compose only, no VRAM traffic (timing diagnostic)")
    ap.add_argument("--out", default="vwf_test.gbc")
    ap.add_argument("--font", default=mf.FONT_FILE)
    ap.add_argument("--size", type=int, default=mf.SIZE)
    args = ap.parse_args()
    build(no_copy=args.no_copy, out_name=args.out, font_file=args.font, size=args.size)
    sys.exit(0)
