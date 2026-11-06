"""drive_probe.py: press START at the title, capture the menu screens and see them."""
import sys
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[2]
ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
OUT = ROOT / "work" / "drive"
OUT.mkdir(parents=True, exist_ok=True)


def shot(pb, name, scale=3):
    img = pb.screen.image
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(OUT / f"{name}.png")


def tick(pb, n):
    for _ in range(n):
        pb.tick(1, True)


def press(pb, button, hold=6, wait=30):
    pb.button_press(button)
    tick(pb, hold)
    pb.button_release(button)
    tick(pb, wait)


def main():
    pb = PyBoy(str(ROM), window="null", sound_emulated=False)
    tick(pb, 3200)
    shot(pb, "0_title")
    press(pb, "start")
    tick(pb, 60)
    shot(pb, "1_after_start")
    press(pb, "start")
    tick(pb, 60)
    shot(pb, "2_after_start2")
    press(pb, "a")
    tick(pb, 120)
    shot(pb, "3_after_a")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
