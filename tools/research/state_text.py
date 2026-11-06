"""state_text.py: turn an mGBA savestate (or a directory of them) into the text that was on screen.

A savestate carries VRAM and the two tile maps, so every visible cell can be matched byte for byte against the game's
font sheet (0xA990B + code*16) and printed as the character it drew. That is how the battle labels in the player's
slot-2 state were decoded (work/slot2_analyze.py), and this generalises it to a whole run so a scene that keeps
playing becomes a transcript instead of a screenshot.

Pair it with mgbarun's STATE_DUMP=1, which writes the raw 0x11800 state next to every screenshot:

    wsl -e bash -lc "cd <repo> && LD_LIBRARY_PATH=/root/mgba/build STATE_DUMP=1 STATE_EVERY=10 \
        /root/mgba/mgbarun build/topnd_en.gbc work/states/slot2.state 8000 out/run"
    python -X utf8 tools/research/state_text.py 'out/run/*.st' out/transcript.txt

Output: one block per state in which something changed, listing the BG rows (screen rows, SCX/SCY applied), the window
rows (when enabled) and the PC, which is what tells a Redrawn screen from a frozen one. Only changed rows are printed,
so the file stays readable over thousands of frames.

    python -X utf8 tools/research/state_text.py STATES [OUT]
"""
import glob
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
VRAM = 0x0400          # mGBA's GB state layout: see work/state_offsets.c
WRAM = 0x4400
IO = 0x0300
SVBK = 0x016A
PC = 0x002A
FONT = 0xA990B


def load_font(rom):
    by_tile = {}
    for code in range(0x100):
        raw = rom[FONT + code * 16:FONT + code * 16 + 16]
        if any(raw):
            by_tile.setdefault(raw, []).append(code)
    return by_tile


def decode_state(st, by_tile):
    """-> ({("BG"|"WIN"|"BUF", row): text}, lcdc, scx, scy, wx, wy)."""
    vram0 = st[VRAM:VRAM + 0x2000]
    io = st[IO:IO + 0x80]
    lcdc, scy, scx, wy, wx = io[0x40], io[0x42], io[0x43], io[0x4A], io[0x4B]

    def tile_offset(n):
        # LCDC bit 4 clear is the SIGNED tile table: tile n lives at 0x9000 + int8(n)*16 (handoff trap 9).
        if lcdc & 0x10:
            return n * 16
        return (0x1000 + ((n ^ 0x80) - 0x80) * 16) & 0x1FFF

    cache = {}

    def as_text(tile):
        if tile in cache:
            return cache[tile]
        off = tile_offset(tile)
        raw = vram0[off:off + 16]
        out = f"<{tile:02X}>"
        for code in by_tile.get(raw, []):
            try:
                ch = cs.decode(bytes([code]), 0)
            except Exception:  # noqa: BLE001
                continue
            if ch and ch.strip():
                out = ch
                break
        cache[tile] = out
        return out

    rows = {}
    base = 0x1C00 if lcdc & 0x08 else 0x1800
    for sy in range(18):
        my = ((scy // 8) + sy) % 32
        rows[("BG", sy)] = "".join(as_text(vram0[base + my * 32 + ((scx // 8) + sx) % 32]) for sx in range(20))
    if lcdc & 0x20:
        wbase = 0x1C00 if lcdc & 0x40 else 0x1800
        for row in range(18):
            if wy + row * 8 >= 144:
                break
            rows[("WIN", row)] = "".join(as_text(vram0[wbase + row * 32 + c]) for c in range(20))
    bank = st[SVBK] & 0x07 or 1
    wsel = st[WRAM + bank * 0x1000:WRAM + (bank + 1) * 0x1000]
    for row in range(18):
        cells = wsel[0x243 + row * 32:0x243 + row * 32 + 32]
        rows[("BUF", row)] = "".join(f"{c:02X}" if c < 0x20 else "." for c in cells)
    return rows, lcdc, scx, scy, wx, wy


def has_kana(s):
    return any("\u3040" <= ch <= "\u30ff" for ch in s if ch != "<")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    pattern = sys.argv[1]
    out = open(sys.argv[2], "w", encoding="utf-8") if len(sys.argv) > 2 else sys.stdout

    def w(line):
        out.write(line + "\n")

    by_tile = load_font(ROM.read_bytes())
    prev = {}
    for f in sorted(glob.glob(pattern)):
        st = Path(f).read_bytes()
        if len(st) != 0x11800:
            continue
        frame = int(os.path.basename(f).split("_")[-1].split(".")[0])
        rows, lcdc, scx, scy, wx, wy = decode_state(st, by_tile)
        changes = [(k, v) for k, v in rows.items() if prev.get(k) != v]
        if changes:
            w(f"--- frame {frame}  LCDC={lcdc:02X} SCX={scx} SCY={scy} WX={wx} WY={wy}  "
              f"pc={st[PC] | (st[PC + 1] << 8):04X}")
            for (layer, row), text in changes:
                if layer == "BUF":
                    continue
                w(f"    {layer}{row:02d} {'KANA' if has_kana(text) else '    '} |{text}|")
        prev = rows
    if out is not sys.stdout:
        out.close()


if __name__ == "__main__":
    main()
