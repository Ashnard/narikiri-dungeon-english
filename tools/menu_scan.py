"""menu_scan.py: analyse one menu screen's text tables.

Menu screens draw text from runs (`[count][tile]...`) that a display list points at (`01 <dst16> <src16>`, terminated
by 0x00), where a tile is `0x40 + glyph_slot`. This tool takes a screen's glyph-list address, finds every display list
that points into the run block in front of it, and prints each run decoded, together with the screen-buffer position
its `dst` selects. That is everything needed to translate the screen.

    python -X utf8 tools/menu_scan.py --glyphs 0x11CC6
    python -X utf8 tools/menu_scan.py --list 0x2809F

Screen-buffer geometry: the buffer is at WRAM 0xD243, 32 tiles wide, so
    row, col = divmod(dst - 0xD243, 0x20)
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUFFER = 0xD243
WIDTH = 0x20
GLYPH_BASE = 0x40


def screen_pos(dst):
    row, col = divmod(dst - BUFFER, WIDTH)
    return row, col


def glyphs_at(screen_file_offset):
    """Read the glyph list at a file offset. It starts with a few control bytes, then the codes, then 0x00."""
    data = ROM.read_bytes()
    end = data.find(b"\x00", screen_file_offset)
    return list(data[screen_file_offset:end])


def scan_list(data, start, glyphs):
    """Yield (record_offset, dst, src) for a display list starting at `start`."""
    rec = start
    while data[rec] == 0x01:
        dst = data[rec + 1] | (data[rec + 2] << 8)
        src = data[rec + 3] | (data[rec + 4] << 8)
        yield rec, dst, src
        rec += 5


def decode_run(data, file_offset, glyphs):
    """Decode the run at a file offset into text using this screen's glyph list."""
    count = data[file_offset]
    chars = []
    for i in range(count):
        tile = data[file_offset + 1 + i]
        slot = tile - GLYPH_BASE
        code = glyphs[slot] if 0 <= slot < len(glyphs) else None
        chars.append(cs.CMAP.get(code, f"<{tile:02X}>") if code else f"<{tile:02X}>")
    return "".join(chars), count


def to_file(bank, addr):
    return bank * 0x4000 + (addr - 0x4000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glyphs", help="file offset of the screen's glyph list")
    ap.add_argument("--list", help="file offset of a display list to scan directly")
    ap.add_argument("--srcbank", type=int, default=4,
                    help="bank the run addresses live in (menu runs are in bank 4)")
    ap.add_argument("--reach", type=lambda s: int(s, 0), default=0x400,
                    help="only lists whose runs are within this distance of the glyph list")
    args = ap.parse_args()

    data = ROM.read_bytes()
    glyphs = glyphs_at(int(args.glyphs, 0)) if args.glyphs else []
    glyph_off = int(args.glyphs, 0) if args.glyphs else None

    if args.list:
        starts = [int(args.list, 0)]
    else:
        # every `01 dst src` record whose dst is inside the screen buffer and whose src is a run near this glyph list
        raw = []
        i = 0
        while i < len(data) - 5:
            if data[i] == 0x01:
                dst = data[i + 1] | (data[i + 2] << 8)
                src = data[i + 3] | (data[i + 4] << 8)
                src_file = to_file(args.srcbank, src) if 0x4000 <= src < 0x8000 else -1
                near = glyph_off is None or abs(src_file - glyph_off) <= args.reach
                if BUFFER <= dst < BUFFER + 0x20 * 18 and 0 <= src_file < len(data) and near:
                    raw.append((i, src_file))
            i += 1
        starts = [(i, s) for i, s in raw if not (i >= 5 and (i - 5, s) in raw)]

    if glyphs:
        print(f"glyph list @{int(args.glyphs,0):#08X} ({len(glyphs)} codes): "
              f"{bytes(glyphs).decode('latin-1')!r}")
        print("slots: " + " ".join(f"{i}:{cs.CMAP.get(c,'?')}" for i, c in enumerate(glyphs)))
        print()

    for start in starts:
        rec_start = start[0] if isinstance(start, tuple) else start
        print(f"--- display list @{rec_start:#08X} (bank {rec_start // 0x4000})")
        for off, dst, src in scan_list(data, rec_start, glyphs):
            src_file = to_file(args.srcbank, src)
            row, col = screen_pos(dst)
            if glyphs:
                text, count = decode_run(data, src_file, glyphs)
            else:
                count = data[src_file]
                text = " ".join(f"{data[src_file + 1 + i]:02X}" for i in range(count))
            print(f"  rec @{off:#08X} dst {dst:#06X} (r{row:2d},c{col:2d}) src {src:#06X} -> file {src_file:#08X}"
                  f"  n={count:2d}  {text!r}")


if __name__ == "__main__":
    main()
