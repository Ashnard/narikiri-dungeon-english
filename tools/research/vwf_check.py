"""vwf_check.py: the VWF renderer's regression test on the prologue.

Compares every tile a map cell references against the golden render of the characters the engine actually sent,
and reports the first difference with both byte strings. This is the check that has to stay green for the
renderer to be trusted - it caught the full stop (0xA1), the bitmap clear and the copy schedule.

    python -X utf8 tools/research/vwf_check.py
"""
from __future__ import annotations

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
    import argparse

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
        sent.append((ctx.memory[0xC700], ctx.register_file.A))

    pb.hook_register(5, HOOK, cb, pb)
    nd.open_prologue(pb)
    nd.prologue_page(pb, 1)
    tiles = {t: bytes(pb.memory[0x8000 + t * 16 + i] for i in range(16)) for t in range(0xE0, 0x100)}
    pb.stop(save=False)

    lines = [[" "] * 16, [" "] * 16]
    for slot, a in sent:
        lines[1 if slot & 0x10 else 0][slot & 0x0F] = chr(a) if a >= 0x20 else " "

    ok = True
    for li, chars in enumerate(lines):
        text = "".join(chars).rstrip() or " "
        text = text.replace("\xa1", ".")           # the project's convention: the full stop is 0xA1
        gold_img = mf.compose(text, table, widths)
        gold = mf.to_tiles(gold_img)
        inked = [x for x in range(mf.LINE_PX)
                 if any(gold_img.getpixel((x, y)) for y in range(8))]
        last_tile = (max(inked) // 8) if inked else 0
        base = 0xE0 + li * 0x10
        bad = [i for i in range(last_tile + 1) if tiles[base + i] != bytes(gold[i])]
        print(f"line {li}: {text!r}  tiles 0..{last_tile}  "
              + ("MATCH" if not bad else f"DIFFER at {bad}"))
        if bad:
            i = bad[0]
            print(f"   rom  {tiles[base + i].hex(' ')}\n   gold {bytes(gold[i]).hex(' ')}")
        ok &= not bad
    print("RESULT:", "renderer output matches the golden model" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
