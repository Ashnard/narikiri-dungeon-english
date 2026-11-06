"""vramtext2.py: read the on-screen text through PyBoy's tile map API.

Prints, for each BG row, the tile identifiers the PPU draws, so the characters of a dialogue line can be
matched to glyph tiles.  Combined with the emulator's screenshot this pins down text encoding.
"""
import sys
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work" / "vramtext2"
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
    name = sys.argv[2]
    keys = sys.argv[3:]
    pb = PyBoy(str(rom), window="null", sound_emulated=False)
    pb.set_emulation_speed(0)
    tick(pb, 3200)
    press(pb, "start", wait=80)
    for k in keys:
        press(pb, k)
    tick(pb, 150)
    d = OUT / name
    d.mkdir(exist_ok=True)
    pb.screen.image.resize((480 * 3, 432 * 3), Image.NEAREST).save(d / "shot.png")
    tm = pb.tilemap_background
    print("shape", tm.shape, "map_offset", tm.map_offset)
    ids = [[tm.tile_identifier(x, y) for x in range(20)] for y in range(18)]
    lines = []
    for r in range(len(ids)):
        row = list(ids[r])
        lines.append(row)
        print(f"row {r:2d}: " + " ".join(f"{v:02X}" for v in row))
    (d / "tiles.txt").write_text("\n".join(" ".join(f"{v:02X}" for v in row) for row in lines), encoding="utf-8")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
