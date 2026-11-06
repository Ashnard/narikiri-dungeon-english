"""menu_sites.py: list every text-draw site that uses a given menu glyph list.

A menu screen draws its text with runs (`[count][tile]...`, tile = `0x40 + glyph_slot`) that live in bank 4. Two forms
address a run, and both are a 2-byte little-endian immediate, so both are patched the same way:

  * a **direct call**:  `LD HL,<run>` / `LD DE,<dst>` ... far call `[CD F7 04][FE 52 04]`
  * a **display list**: `01 <dst16> <src16>` records, `0x00`-terminated

This tool finds both, keeps the ones whose run decodes with the given glyph list (every tile inside the slot window),
and prints the position the `dst` selects in the 32-wide screen buffer at WRAM 0xD243, plus the offset of the address
immediate so a patch can re-point it.

    python -X utf8 tools/menu_sites.py --glyphs 0x11CC6
    python -X utf8 tools/menu_sites.py --glyphs 0x12D87 --all
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUF = 0xD243
WIDTH = 0x20
ROWS = 18
GLYPH_BASE = 0x40
SRC_BANK = 4
FAR_DRAW = bytes([0xCD, 0xF7, 0x04, 0xFE, 0x52, 0x04])   # far call 0x52FE in bank 4


def to_file(addr, bank=SRC_BANK):
    return bank * 0x4000 + (addr - 0x4000)


def read_glyphs(data, offset):
    end = data.find(b"\x00", offset)
    return list(data[offset:end])


def decode(data, run_addr, glyphs, base):
    """Decode a run at a bank-4 window address. Returns (text, count) or None if it is not a run for this list."""
    foff = to_file(run_addr)
    if not (0 <= foff < len(data) - 1):
        return None
    count = data[foff]
    if count == 0 or count > 0x40:
        return None
    tiles = data[foff + 1:foff + 1 + count]
    if len(tiles) != count:
        return None
    for t in tiles:
        if not (base <= t < base + len(glyphs)):
            return None
    chars = []
    for t in tiles:
        code = glyphs[t - base]
        chars.append(cs.CMAP.get(code, f"<{t:02X}>"))
    return "".join(chars), count


def find_direct_sites(data):
    """Yield (src_imm_offset, src, dst) for `LD HL,<src>` ... `LD DE,<dst>` ... far draw."""
    pos = 0
    while True:
        i = data.find(FAR_DRAW, pos)
        if i < 0:
            return
        pos = i + 1
        src = dst = None
        src_off = None
        for back in range(3, 16):
            j = i - back
            if j < 0:
                continue
            if src is None and data[j] == 0x21:
                v = data[j + 1] | (data[j + 2] << 8)
                if 0x4000 <= v < 0x8000:
                    src, src_off = v, j + 1
            if dst is None and data[j] == 0x11:
                v = data[j + 1] | (data[j + 2] << 8)
                if BUF <= v < BUF + WIDTH * ROWS:
                    dst = v
        if src is not None and dst is not None:
            yield src_off, src, dst


def find_list_sites(data):
    """Yield (src_imm_offset, src, dst) for every `01 <dst16> <src16>` record pointing into the buffer."""
    i = 0
    while i < len(data) - 5:
        if data[i] == 0x01:
            dst = data[i + 1] | (data[i + 2] << 8)
            src = data[i + 3] | (data[i + 4] << 8)
            if BUF <= dst < BUF + WIDTH * ROWS and 0x4000 <= src < 0x8000:
                yield i + 3, src, dst
        i += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glyphs", required=True, help="file offset of the screen's glyph list")
    ap.add_argument("--base", type=lambda s: int(s, 0), default=GLYPH_BASE,
                    help="VRAM tile of glyph slot 0 (0x40 for most screens; the upload prefix differs per screen)")
    ap.add_argument("--all", action="store_true", help="also show sites whose run does not decode")
    ap.add_argument("--max-dist", type=lambda s: int(s, 0), default=0x2000,
                    help="only sites whose run is within this distance of the glyph list")
    args = ap.parse_args()

    data = ROM.read_bytes()
    glyphs = read_glyphs(data, int(args.glyphs, 0))
    glyph_off = int(args.glyphs, 0)
    print(f"glyph list @{glyph_off:#08X}; {len(glyphs)} slots; base tile {args.base:#04X}: "
          f"{''.join(cs.CMAP.get(c, '.') for c in glyphs)!r}")
    print()

    rows = []
    for source, sites in (("call", find_direct_sites(data)), ("list", find_list_sites(data))):
        for imm, src, dst in sites:
            dec = decode(data, src, glyphs, args.base)
            if dec is None and not args.all:
                continue
            if abs(to_file(src) - glyph_off) > args.max_dist:
                continue
            row, col = divmod(dst - BUF, WIDTH)
            text, count = dec if dec else ("?", -1)
            rows.append((to_file(src), source, imm, src, dst, row, col, count, text))

    rows.sort()
    for foff, source, imm, src, dst, row, col, count, text in rows:
        print(f"  run {src:#06X} f{foff:#07X} n={count:2d} (r{row:2d},c{col:2d}) "
              f"{source} imm@{imm:#08X}  {text!r}")
    print(f"\n{len(rows)} site(s)")


if __name__ == "__main__":
    main()
