"""vwf_check.py: the VWF renderer's regression test on the prologue.

For every engine page (a page starts at the engine's own 0x4065) it compares **what the map actually shows** - cell by
cell, through the tile id each cell points at - against the golden render of the characters the engine sent for that
line. That is stronger than the old slot-keyed check in two ways:

  * a cell the engine never mapped is not silently skipped any more (the density bug hid in exactly such a cell: the
    renderer's old src test copied the raw Japanese full stop into the page's last cell, and the check never looked at
    it because it only compared columns that had a captured slot);
  * a blank cell has to be blank on screen, so leftovers from the previous page are caught.

The golden model applies the same code -> glyph mapping the composer does, because the game's charmap is not ASCII:
0xA1 is the full stop, 0x2E is the comma, 0x2D is "=".

    python -X utf8 tools/research/vwf_check.py [--rom R] [--font F] [--size N] [--pages 3]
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

ROM = ROOT / "build" / "topnd_en.gbc"
HOOK = asm_blitter.COMPOSE_BASE + 3     # just after the character fetch inside the compose routine
MAP_ROWS = (0x99C0, 0x9A00)             # rows 14 and 16, the two text lines
MAP_COL0 = 2                            # text starts at map column 2


def golden_char(code: int) -> str:
    """The character the composer draws for a ROM text byte (see tools/asm_blitter.py's remap)."""
    if code == 0xA1:
        return "."
    if code == 0x2E:
        return ","
    if code == 0x2D:
        return "="
    if 0x20 <= code < 0x80:
        return chr(code)
    return "."                           # the composer's fallback for any other high code


def settled_map(memory) -> bytes:
    out = bytearray()
    for base in MAP_ROWS:
        out += bytes(memory[base + c] for c in range(32))
    for t in range(0x80, 0x100):
        out += bytes(memory[0x8000 + t * 16 + i] for i in range(16))
    return bytes(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(ROM))
    ap.add_argument("--font", default=mf.FONT_FILE)
    ap.add_argument("--size", type=int, default=mf.SIZE)
    ap.add_argument("--pages", type=int, default=3)
    args = ap.parse_args()
    rom = Path(args.rom)
    if not rom.exists():
        print(f"missing {rom} - run tools/build.py first")
        return 2
    ram = rom.with_suffix(".gbc.ram")
    if ram.exists():
        ram.unlink()

    fnt = ImageFont.truetype(str(mf.FONTS / args.font), args.size)
    cs = mf.charset()
    table = {c: mf.glyph_bits(fnt, c) for c in cs}
    widths = {c: max(1, round(fnt.getlength(c))) for c in cs}
    widths[" "] = max(2, widths[" "])

    pb = nd.new_emulator(rom)
    events: list[tuple] = []             # ("page",) markers and (row, col, slot, char) compositions

    def page_cb(ctx):
        events.append(("page",))

    def compose_cb(ctx):
        m = ctx.memory
        events.append((m[0xC704] & 1, m[0xC705], m[0xC700], ctx.register_file.A))

    pb.hook_register(5, asm_blitter.PAGE_START, page_cb, pb)
    pb.hook_register(5, HOOK, compose_cb, pb)
    nd.open_prologue(pb)

    ok = True
    for page in range(1, args.pages + 1):
        prev, stable = None, 0
        while stable < 8:
            for _ in range(8):
                pb.tick(1, True)
            cur = settled_map(pb.memory)
            stable = stable + 1 if cur == prev else 0
            prev = cur

        starts = [i for i, ev in enumerate(events) if ev[0] == "page"]
        texts = ["", ""]
        for ev in events[starts[-1] + 1:]:
            row, col, slot, a = ev
            if a < 0x20:                    # a control code is not a glyph
                continue
            if row in (0, 1) and col < 16:  # column 16 is the overflow character the composer skips
                texts[row] += golden_char(a)
        line_reports = []
        for line in (0, 1):
            gold_img = mf.compose(texts[line], table, widths)
            gold = mf.to_tiles(gold_img)
            bad = []
            for cell in range(mf.TILES):
                tile = pb.memory[MAP_ROWS[line] + MAP_COL0 + cell]
                got = bytes(pb.memory[0x8000 + tile * 16 + i] for i in range(16))
                want = bytes(gold[cell])
                if got != want:
                    bad.append((cell, tile, got, want))
            if bad:
                ok = False
                cell, tile, got, want = bad[0]
                line_reports.append(f"line {line} {texts[line]!r}: {len(bad)} cell(s) differ, first cell {cell} "
                                    f"(tile {tile:#04x})\n      rom  {got.hex(' ')}\n      gold {want.hex(' ')}")
            else:
                line_reports.append(f"line {line} {texts[line]!r} MATCH")
        print(f"page {page}:")
        for report in line_reports:
            print(f"  {report}")

        if page < args.pages:
            n_pages = len(starts)
            pb.button_press("a")
            for _ in range(6):
                pb.tick(1, True)
            pb.button_release("a")
            for _ in range(600):            # wait for the next engine page to start
                pb.tick(1, True)
                if sum(1 for ev in events if ev[0] == "page") > n_pages:
                    break
            else:
                print(f"page {page}: the next engine page never started")
                ok = False
                break
    pb.stop(save=False)
    print("RESULT:", "renderer output matches the golden model" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
