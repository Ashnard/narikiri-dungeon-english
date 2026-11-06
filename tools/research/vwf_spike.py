"""vwf_spike.py: prove the two-glyphs-per-tile idea inside the real engine, without touching the ROM.

Variable-width text needs 8 pixels of BG tile to hold two 4-pixel glyphs. Before writing any Z80, this composes those
tiles in Python, writes them into VRAM and points a dialogue row at them, then screenshots the result. If the box shows
"SAVE WHAT YOU WANT KEPT" at ~30 characters per line, the approach is sound and the renderer rewrite is worth doing. If
it looks wrong, no amount of assembly would have saved it.

Nothing is persisted: this mutates a running emulator only.

    python -X utf8 tools/research/vwf_spike.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

import nd

ROOT = nd.ROOT
PACK = ROOT.parent / "condensed-font-pack" / "condensed.png"
STATES = ROOT / "work" / "states"
OUT = ROOT / "work" / "font"
TEXT = "SAVE WHAT YOU WANT KEPT NOW"
TILE_SLOT = 0x40          # first VRAM tile to overwrite for the experiment
SCREEN_X = 2              # first map column of the text row


def pack_glyph(sheet, ch):
    """4-px-wide bitmap of `ch` from the condensed sheet (ink = palette indices 2 and 4)."""
    idx = ord(ch) - 32
    if idx < 0 or idx >= 16 * 14:
        return np.zeros((8, 4), dtype=bool)
    c, r = idx % 16, idx // 16
    cell = np.isin(sheet[r * 8:(r + 1) * 8, c * 8:(c + 1) * 8], (2, 4))
    return cell[:, :4]


def pair_to_tile(left, right):
    """8x8 tile from two 4-px glyphs."""
    out = np.zeros((8, 8), dtype=bool)
    out[:, :4] = left
    out[:, 4:] = right
    return out


def tile_bytes(shape):
    """Pack an 8x8 shape as a GB 2bpp tile using value 3 for ink (which is how this ROM stores its glyphs)."""
    out = bytearray()
    for y in range(8):
        lo = hi = 0
        for x in range(8):
            if shape[y, x]:
                lo = (lo << 1) | 1
                hi = (hi << 1) | 1
            else:
                lo <<= 1
                hi <<= 1
        out += bytes([lo, hi])
    return bytes(out)


def find_map_base(pb):
    """Which of the two BG map bases (0x9800 / 0x9C00) the tilemap API is reading, found by matching a known cell."""
    tm = pb.tilemap_background
    for base in (0x9800, 0x9C00):
        if all(pb.memory[base + 14 * 32 + c] == (tm.tile_identifier(c, 14) & 0xFF) for c in range(2, 8)):
            return base
    raise RuntimeError("neither BG map base matches the tilemap API")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sheet = np.asarray(Image.open(PACK))
    glyphs = [pack_glyph(sheet, ch) for ch in TEXT]
    if len(glyphs) % 2:
        glyphs.append(np.zeros((8, 4), dtype=bool))

    tiles = [pair_to_tile(glyphs[i], glyphs[i + 1]) for i in range(0, len(glyphs), 2)]
    print(f"{len(TEXT)} chars -> {len(tiles)} tiles (2 glyphs each)")

    pb = nd.new_emulator(ROOT / "build" / "topnd_en.gbc")
    with open(STATES / "gameplay_en.state", "rb") as fh:
        pb.load_state(fh)
    nd.settle(pb, max_rounds=30)
    # Press A past the opening tutorial so the engine is not redrawing a message over the experiment. Injecting while a
    # page was on screen just got overwritten by the next glyph and proved nothing.
    for _ in range(140):
        nd.press(pb, "a", hold=4)
        for _ in range(10):
            pb.tick(1, True)
    pb.screen.image.save(OUT / "spike_before.png")

    base = find_map_base(pb)
    print(f"BG map base for the dialogue rows: {base:#06x}")

    # write tile data straight into VRAM
    for i, shape in enumerate(tiles):
        addr = 0x8000 + (TILE_SLOT + i) * 16
        for j, byte in enumerate(tile_bytes(shape)):
            pb.memory[addr + j] = byte

    # point the dialogue text row at those tiles
    for i in range(len(tiles)):
        pb.memory[base + 14 * 32 + SCREEN_X + i] = TILE_SLOT + i

    for _ in range(30):
        pb.tick(1, True)
    pb.screen.image.save(OUT / "spike_after.png")
    print("wrote", OUT / "spike_before.png", "and", OUT / "spike_after.png")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
