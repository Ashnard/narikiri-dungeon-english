"""glyphs3.py: render glyph tiles as drawn in a text box, via PyBoy's tile image API.

Args: <rom> <name> <tile-start-hex> <count> [keys...]
Renders tile indices start..start+count-1 with the current palette, plus the whole screen.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[2]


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
    start = int(sys.argv[3], 16)
    count = int(sys.argv[4], 0)
    keys = sys.argv[5:]
    out = ROOT / "work" / "glyphs3" / name
    out.mkdir(parents=True, exist_ok=True)
    pb = PyBoy(str(rom), window="null", sound_emulated=False)
    pb.set_emulation_speed(0)
    tick(pb, 3200)
    press(pb, "start", wait=80)
    press(pb, "a")
    tick(pb, 60)
    press(pb, "a")
    tick(pb, 60)
    for k in keys:
        press(pb, k)
    tick(pb, 120)
    pb.screen.image.resize((480 * 3, 432 * 3), Image.NEAREST).save(out / "shot.png")

    imgs = []
    hi = pb.memory.__reduce__()[2][0].__reduce__()[2]
    lcd = [x for x in hi if type(x).__name__ == "LCD"][0]
    vram0 = bytes(lcd.__reduce__()[2][3])
    for t in range(start, start + count):
        off = t * 16
        if off + 16 > len(vram0):
            continue
        a = np.zeros((8, 8, 3), dtype=np.uint8)
        for y in range(8):
            lo, hi_ = vram0[off + y * 2], vram0[off + y * 2 + 1]
            for x in range(8):
                v = ((lo >> (7 - x)) & 1) | (((hi_ >> (7 - x)) & 1) << 1)
                a[y, x] = [(30, 30, 40), (200, 200, 210), (255, 200, 120), (255, 255, 255)][v]
        imgs.append(a)
    scale, cols = 4, 16
    rows = (len(imgs) + cols - 1) // cols
    sheet = np.full((rows * 9 * scale, cols * 9 * scale, 3), 40, dtype=np.uint8)
    for i, a in enumerate(imgs):
        cx, cy = (i % cols) * 9 * scale, (i // cols) * 9 * scale
        up = np.repeat(np.repeat(a, scale, axis=0), scale, axis=1)
        sheet[cy:cy + 8 * scale, cx:cx + 8 * scale] = up
    Image.fromarray(sheet).save(out / "tiles.png")
    print("wrote", out / "tiles.png")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
