"""boot_probe.py: boot the ROM headlessly with PyBoy and save frames + WRAM at intervals.

Evidence only: this establishes (a) that the emulator runs the dump, (b) what the first screens look like,
and (c) where the game keeps its "screen id" in RAM, so later scripts can warp deterministically.
"""
import sys
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[2]
ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
OUT = ROOT / "work" / "boot"
OUT.mkdir(parents=True, exist_ok=True)


def shot(pb, name, scale=3):
    img = pb.screen.image
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(OUT / f"{name}.png")


def main():
    pb = PyBoy(str(ROM), window="null", sound_emulated=False)
    total = 0
    marks = [60, 120, 240, 360, 480, 600, 900, 1200, 1800, 2400, 3000]
    for m in marks:
        while total < m:
            pb.tick(1, True)
            total += 1
        shot(pb, f"f{m:04d}")
        print(f"frame {m}: PC={pb.register_file.PC if hasattr(pb, 'register_file') else '?'}")
    pb.stop(save=False)
    print("wrote", len(list(OUT.glob("*.png"))), "screens to", OUT)


if __name__ == "__main__":
    main()
