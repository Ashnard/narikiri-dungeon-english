"""verify_screen.py: boot a ROM, advance the prologue N times, and screenshot - the visual gate for a build.

    python -X utf8 verify_screen.py --rom build/topnd_en.gbc --presses 8 --out work/qa/p8.png

The prologue is the quickest place to see arbitrary text: page 1 appears after START + A, and each further A press
turns a page, so a string patched into the prologue shows up without playing the game.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

import nd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(nd.ROM))
    ap.add_argument("--presses", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--scale", type=int, default=4)
    args = ap.parse_args()

    rom = Path(args.rom)
    out = Path(args.out) if args.out else (nd.ROOT / "work" / "qa" / f"press{args.presses}.png")
    out.parent.mkdir(parents=True, exist_ok=True)

    from pyboy import PyBoy
    pb = PyBoy(str(rom), window="null", sound_emulated=False)
    pb.set_emulation_speed(0)
    nd.open_prologue(pb)
    nd.settle(pb)
    for _ in range(args.presses):
        nd.press(pb, "a")
        nd.settle(pb, max_rounds=40)
    img = pb.screen.image
    img.resize((img.width * args.scale, img.height * args.scale), Image.NEAREST).save(out)
    tiles = nd.text_tiles(pb)
    print(f"{rom.name} presses={args.presses} -> {out}")
    if tiles:
        print("  text cells:", " ".join(f"{t:02X}" for t in tiles[:24]))
    else:
        print("  no text box on screen")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
