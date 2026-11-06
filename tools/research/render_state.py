"""render_state.py: draw the frozen screen straight out of an mGBA savestate, with no emulator.

mGBA writes a PNG whose `gbAs` chunk is a zlib-compressed state. The window cannot be captured (accelerated surface
returns blank through PrintWindow), so the screen has to be reconstructed: find VRAM inside the blob, read the BG tile
map and the tile data, and paint it.

The VRAM offset is found by trying the plausible block offsets and scoring the result - a real screen has structure,
whereas a wrong offset produces noise or a blank field.

    python -X utf8 tools/research/render_state.py states/hangafterintro.ss0
"""
import struct
import sys
import zlib
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work" / "stateshots"


def load_state(path):
    b = Path(path).read_bytes()
    assert b[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10]), "not a PNG-wrapped state"
    i = 8
    raw = None
    while i < len(b):
        ln = struct.unpack(">I", b[i:i + 4])[0]
        typ = b[i + 4:i + 8].decode("latin-1")
        if typ == "gbAs":
            raw = zlib.decompress(b[i + 8:i + 8 + ln])
        i += 12 + ln
    return raw


PALETTE = [(255, 255, 255), (170, 170, 170), (85, 85, 85), (0, 0, 0)]


def tile_pixels(vram, index):
    """8x8 pixels of tile `index` as 2-bit values."""
    off = index * 16
    px = []
    for y in range(8):
        lo = vram[off + y * 2] if off + y * 2 < len(vram) else 0
        hi = vram[off + y * 2 + 1] if off + y * 2 + 1 < len(vram) else 0
        row = []
        for x in range(8):
            row.append(((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1))
        px.append(row)
    return px


def render(vram, map_base, signed_tiles=False):
    img = Image.new("RGB", (160, 144), (255, 255, 255))
    px = img.load()
    base = 0x1000 if map_base == 0x9C00 else 0x0
    for row in range(18):
        for col in range(20):
            idx = vram[base + row * 32 + col]
            if signed_tiles:
                idx = idx if idx < 128 else idx + 128
            tile = tile_pixels(vram, idx)
            for y in range(8):
                for x in range(8):
                    px[col * 8 + x, row * 8 + y] = PALETTE[tile[y][x]]
    return img


def score(img):
    """A real screen has a mix of colours but large uniform areas; noise scores badly."""
    colours = img.getcolors(maxcolors=1 << 20) or []
    total = 160 * 144
    if not colours:
        return -1
    biggest = max(c for c, _ in colours)
    if biggest == total:
        return -1                      # completely blank
    return biggest / total


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    path = sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "states" / "hangafterintro.ss0"
    raw = load_state(path)
    print(f"state: {len(raw)} bytes")

    results = []
    for vram_off in range(0, len(raw) - 0x2000, 0x400):
        vram = raw[vram_off:vram_off + 0x2000]
        for map_base, signed in ((0x9800, False), (0x9C00, False), (0x9800, True), (0x9C00, True)):
            img = render(vram, map_base, signed)
            s = score(img)
            if s > 0:
                results.append((s, vram_off, map_base, signed, img))
    results.sort(key=lambda r: -r[0])
    print(f"{len(results)} plausible VRAM candidate(s)")
    for s, off, mb, sg, _ in results[:6]:
        print(f"   vram {off:#06x} map {mb:#06x} signed={sg} largest-colour {s:.2f}")

    for rank, (s, off, mb, sg, img) in enumerate(results[:3], 1):
        name = OUT / f"cand{rank}_{off:06x}_{mb:06x}_{int(sg)}.png"
        img.resize((160 * 3, 144 * 3), Image.NEAREST).save(name)
        print("wrote", name)


if __name__ == "__main__":
    main()
