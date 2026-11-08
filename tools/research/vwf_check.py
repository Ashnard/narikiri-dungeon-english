"""vwf_check.py: the VWF renderer's regression test on the prologue.

Compares every tile the map references against the golden render of the characters the engine actually sent for that
line, and reports the first difference with both byte strings. This is the check that has to stay green for the
renderer to be trusted - it caught the full stop (0xA1), the bitmap clear, the copy schedule and the doubled
overflow character.

The engine's column counts 8-px *cells* now (the composer advances it when the pen crosses a cell boundary), so
characters are grouped by the engine's row and kept in arrival order - several characters share a cell.

    python -X utf8 tools/research/vwf_check.py [--rom R] [--font F] [--size N]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import asm_blitter                     # noqa: E402
import make_font_vwf as mf             # noqa: E402
import nd                              # noqa: E402
from PIL import ImageFont              # noqa: E402

ROM = ROOT / "work" / "vwf" / "vwf_test.gbc"
HOOK = asm_blitter.COMPOSE_BASE + 3    # just after the character fetch inside the compose routine


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(ROM))
    ap.add_argument("--font", default=mf.FONT_FILE)
    ap.add_argument("--size", type=int, default=mf.SIZE)
    args = ap.parse_args()
    rom = Path(args.rom)
    if not rom.exists():
        print(f"missing {rom} - run tools/research/vwf_build.py first")
        return 2

    fnt = ImageFont.truetype(str(mf.FONTS / args.font), args.size)
    cs = mf.charset()
    table = {c: mf.glyph_bits(fnt, c) for c in cs}
    widths = {c: max(1, round(fnt.getlength(c))) for c in cs}
    widths[" "] = max(2, widths[" "])

    pb = nd.new_emulator(rom)
    sent = []

    def cb(ctx):
        m = ctx.memory
        sent.append((m[0xC704] & 1, m[0xC705], m[0xC700], ctx.register_file.A))

    pb.hook_register(5, HOOK, cb, pb)
    nd.open_prologue(pb)
    nd.prologue_page(pb, 1)
    for _ in range(240):                      # let the page finish typing and the tiles settle
        pb.tick(1, True)
    tiles = {t: bytes(pb.memory[0x8000 + t * 16 + i] for i in range(16)) for t in range(0x80, 0x100)}
    pb.stop(save=False)

    lines = [["", {}] for _ in range(2)]        # the text in arrival order, and cell -> tile slot
    for row, col, slot, a in sent:
        if not 0 <= row < 2 or col >= 16:       # column 16 is the overflow character the composer skips
            continue
        lines[row][0] += chr(a) if a >= 0x20 else " "
        lines[row][1][col] = slot

    ok = True
    for li, (text, cells) in enumerate(lines):
        text = text.replace("\xa1", ".").rstrip()     # the project's convention: the full stop is 0xA1
        if not text.strip():
            continue
        gold_img = mf.compose(text, table, widths)
        gold = mf.to_tiles(gold_img)
        inked = [x for x in range(mf.LINE_PX) if any(gold_img.getpixel((x, y)) for y in range(8))]
        last_cell = (max(inked) // 8) if inked else 0
        bad = [c for c in range(last_cell + 1) if c in cells and tiles[cells[c]] != bytes(gold[c])]
        print(f"line {li}: {text!r}  cells 0..{last_cell}  "
              + ("MATCH" if not bad else f"DIFFER at cells {bad}"))
        if bad:
            c = bad[0]
            print(f"   rom  {tiles[cells[c]].hex(' ')}\n   gold {bytes(gold[c]).hex(' ')}")
        ok &= not bad
    print("RESULT:", "renderer output matches the golden model" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
