"""vwf_patch.py: install the variable-width font renderer into a built ROM image.

This is the build step; `tools/research/vwf_build.py` is the test builder that runs it on a fresh dump. The renderer
is two routines and their tables, placed in free space the dump already has - the release artifact is an IPS patch,
and IPS cannot grow a file, so no new banks:

    bank 6, 0x7AE2  executor     the display-list replacement: copies one composed tile per record
    bank 5, 0x7AF5  compose      the variable-width blit, runs during the frame in the builder's own bank
    bank 5, 0x7C00  advances     indexed by character code - 0x20
    bank 5, 0x7C60  glyphs       indexed by (character code - 0x20) * 8
    bank 5, 0x7F60  advance      decides when the pen has crossed into a new 8-px cell

Hooks:

    0x14086  CALL 0x163D  ->  CALL 0x7AF5      the builder fetches each character through the composer
    0x15F8   LD A,2A...   ->  JP 0x3F1F        the executor entry: select bank 6, run the new executor

plus the three bank-0 stubs at 0x3F1F (entry), 0x3F7F (copy + return) and the per-cell advance patch.

    python -X utf8 tools/vwf_patch.py [--density]     # patches build/topnd_en.gbc in place
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import asm_blitter                     # noqa: E402
import make_font_vwf as mf             # noqa: E402
from PIL import ImageFont              # noqa: E402

EXECUTOR = 0x15F8
BUILDER = 0x14086
EXPECT_BUILDER = bytes([0xCD, 0x3D, 0x16])          # CALL 0x163D
EXPECT_EXECUTOR = bytes([0x3E, 0x2A, 0xEA, 0x00, 0x21])   # LD A,2A ; LD (2100),A


def font_tables(font_file: str, size: int) -> tuple[bytes, bytes]:
    """Advances indexed by code - 0x20 (0x60 entries) and glyphs indexed by (code - 0x20) * 8."""
    fnt = ImageFont.truetype(str(mf.FONTS / font_file), size)
    adv = bytearray(0x60)
    gly = bytearray(0x60 * 8)
    for ch in mf.charset():
        code = ord(ch)
        if not 0x20 <= code < 0x80:
            continue
        i = code - 0x20
        adv[i] = max(1, round(fnt.getlength(ch)))
        gly[i * 8:(i + 1) * 8] = bytes(mf.glyph_bits(fnt, ch))
    adv[0] = max(2, adv[0])                          # a space must have width even if the font disagrees
    return bytes(adv), bytes(gly)


def apply(image: bytearray, font_file: str | None = None, size: int | None = None,
          density: bool = False) -> None:
    """Patch `image` in place. Raises if any hook site or free region is not what this step expects."""
    font_file = font_file or mf.FONT_FILE
    size = size or mf.SIZE
    executor = asm_blitter.build_executor().bytes()
    compose = asm_blitter.build_compose().bytes()
    advance = asm_blitter.build_advance().bytes()
    adv, gly = font_tables(font_file, size)

    # executor: bank 0x80, which only exists once the image has been expanded to 4 MB (tools/expand_rom.py)
    ex_off = asm_blitter.EXEC_BANK * 0x4000 + (asm_blitter.EXEC_BASE - 0x4000)
    if len(image) < ex_off + len(executor):
        raise SystemExit(f"image is {len(image)} bytes: expand it to 4 MB (tools/expand_rom.py) before installing "
                         f"the renderer, whose executor lives at bank {asm_blitter.EXEC_BANK:#04x}")
    if any(image[ex_off:ex_off + len(executor)]):
        raise SystemExit(f"executor target {asm_blitter.EXEC_BANK:#04x}:{asm_blitter.EXEC_BASE:#06X} is not free")
    image[ex_off:ex_off + len(executor)] = executor

    # compose, its tables and the cell advance: bank 5's zero tail
    b5 = 5 * 0x4000
    for addr, blob, name in (
        (asm_blitter.COMPOSE_BASE, compose, "compose"),
        (asm_blitter.ADV_BASE, adv, "advances"),
        (asm_blitter.GLYPH_BASE, gly, "glyphs"),
        (asm_blitter.ADVANCE_BASE, advance, "advance"),
    ):
        off = b5 + (addr - 0x4000)
        if any(image[off:off + len(blob)]):
            raise SystemExit(f"{name} target {addr:#06X} in bank 5 is not free")
        image[off:off + len(blob)] = blob

    # the bank-0 stubs
    for addr, blob in asm_blitter.stub():
        if any(image[addr:addr + len(blob)]):
            raise SystemExit(f"stub target {addr:#06X} is not free")
        image[addr:addr + len(blob)] = blob

    # hooks
    if image[BUILDER:BUILDER + 3] != EXPECT_BUILDER:
        raise SystemExit(f"builder hook site {BUILDER:#06X} does not hold CALL 0x163D")
    image[BUILDER] = 0xCD
    image[BUILDER + 1] = asm_blitter.COMPOSE_BASE & 0xFF
    image[BUILDER + 2] = asm_blitter.COMPOSE_BASE >> 8

    if image[EXECUTOR:EXECUTOR + len(EXPECT_EXECUTOR)] != EXPECT_EXECUTOR:
        raise SystemExit(f"executor hook site {EXECUTOR:#06X} does not hold the bank-select prologue")
    image[EXECUTOR] = 0xC3
    image[EXECUTOR + 1] = asm_blitter.STUB & 0xFF
    image[EXECUTOR + 2] = asm_blitter.STUB >> 8

    if density:
        slot_inc = bytes([0x3C, 0xEA, 0x00, 0xC7])
        if image[0x140F3:0x140F7] != slot_inc:
            raise SystemExit(f"slot increment at 0x140F3 expected {slot_inc.hex()}, "
                             f"found {image[0x140F3:0x140F7].hex()}")
        image[0x140F3:0x140F7] = b"\x00\x00\x00\x00"
        col_inc = bytes([0x21, 0x05, 0xC7, 0x34])
        if image[0x140FF:0x14103] != col_inc:
            raise SystemExit(f"column increment at 0x140FF expected {col_inc.hex()}, "
                             f"found {image[0x140FF:0x14103].hex()}")
        image[0x140FF] = 0xCD
        image[0x14100] = asm_blitter.ADVANCE_BASE & 0xFF
        image[0x14101] = asm_blitter.ADVANCE_BASE >> 8
        image[0x14102] = 0x00
        if image[0x140AB] != 0x11:
            raise SystemExit(f"overhang constant at 0x140AB expected 0x11, found {image[0x140AB]:#04x}")
        image[0x140AB] = 0x10


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", nargs="?", default=str(ROOT / "build" / "topnd_en.gbc"))
    ap.add_argument("--font", default=None)
    ap.add_argument("--size", type=int, default=None)
    ap.add_argument("--density", action="store_true")
    args = ap.parse_args()
    path = Path(args.rom)
    image = bytearray(path.read_bytes())
    apply(image, args.font, args.size, args.density)
    path.write_bytes(bytes(image))
    print(f"== installed the variable-width renderer in {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
