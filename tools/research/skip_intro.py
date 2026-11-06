"""skip_intro.py: screenshot the game's opening sequence so the exact A-press count to gameplay is known.

The credits and the title screen do not use the dialogue box, so "the box is blank" is not a usable signal for
"gameplay has started". This just presses A a fixed number of times, saving a frame every few presses, and prints the
screen hash at each one - when the hash stops changing the game is sitting on a static screen (title, menu) and needs a
different button.

    python -X utf8 tools/research/skip_intro.py --presses 160 --every 4
"""
import argparse
import hashlib
from pathlib import Path

import nd

OUT = nd.ROOT / "work" / "skip"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--presses", type=int, default=160)
    ap.add_argument("--every", type=int, default=4)
    ap.add_argument("--button", default="a")
    ap.add_argument("--rom", default=None, help="ROM to drive; defaults to the Japan dump via nd.new_emulator")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    rom = Path(args.rom) if args.rom else None
    pb = nd.new_emulator(rom) if rom else nd.new_emulator()
    nd.boot(pb)
    for i in range(args.presses):
        nd.press(pb, args.button)
        for _ in range(20):
            pb.tick(1, True)
        if i % args.every == 0 or i == args.presses - 1:
            img = pb.screen.image
            digest = hashlib.sha256(img.tobytes()).hexdigest()[:8]
            img.save(OUT / f"a{i:03d}.png")
            print(f"  press {i:3d}  {digest}")
    pb.stop(save=False)
    print("frames in", OUT)


if __name__ == "__main__":
    main()
