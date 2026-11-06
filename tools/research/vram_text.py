"""vram_text.py: decode the on-screen text box from tiles the PPU actually draws.

Text is drawn in the BG map; each glyph is 8x8.  We render the frame, locate the box, and log the tile
numbers per cell so the byte used for each character can be tied to glyph tiles.

Usage: vram_text.py <rom> <keys...> [--shot NAME]
"""
import sys
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work" / "vramtext"
OUT.mkdir(parents=True, exist_ok=True)


def tick(pb, n):
    for _ in range(n):
        pb.tick(1, True)


def press(pb, button, hold=6, wait=40):
    pb.button_press(button)
    tick(pb, hold)
    pb.button_release(button)
    tick(pb, wait)


def main():
    rom = Path(sys.argv[1])
    keys = [k for k in sys.argv[2:] if not k.startswith("--")]
    pb = PyBoy(str(rom), window="null", sound_emulated=False)
    tick(pb, 3200)
    press(pb, "start", wait=80)
    for k in keys:
        press(pb, k)
    tick(pb, 120)
    pb.screen.image.resize((480 * 3, 432 * 3), Image.NEAREST).save(OUT / "shot.png")

    # which BG map row/col holds glyphs: look at tile map and count non-blank tiles
    disp = pb.memory[0xFF40]
    scy, scx = pb.memory[0xFF42], pb.memory[0xFF43]
    print(f"LCDC={disp:#04x} SCX={scx} SCY={scy} WX={pb.memory[0xFF4B]} WY={pb.memory[0xFF4A]}")
    vram = pb.memory[0x8000:0xA000]
    mapbase = 0x9C00 if disp & 0x08 else 0x9800
    for row in range(4 + scy // 8, 18):
        r = row % 32
        tiles = [vram[mapbase - 0x8000 + r * 32 + c] for c in range(20)]
        nz = sum(1 for t in tiles if t)
        print(f"row {r:2d} nz={nz:2d} :", " ".join(f"{t:02X}" for t in tiles))
    pb.stop(save=False)


if __name__ == "__main__":
    main()
