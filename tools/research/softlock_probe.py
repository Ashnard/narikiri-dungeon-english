"""softlock_probe.py: drive the game into the starting house and walk left, capturing every step.

The user reported a soft lock walking into the room on the left of the starting house. This reproduces it headless:
dismiss the intro, find the first frame that is NOT the dialogue box (i.e. gameplay), then tap LEFT once per step and
save a screenshot each time. A soft lock shows up as a screen that stops changing while the player still cannot move.

    python -X utf8 tools/research/softlock_probe.py            # the built English ROM
    python -X utf8 tools/research/softlock_probe.py --vanilla  # the untouched Japan dump, for comparison
"""
import argparse
from pathlib import Path

import nd

OUT = nd.ROOT / "work" / "softlock"


def advance_intro(pb, limit=60):
    """Press A until the dialogue box stays blank for a few checks, i.e. the intro has handed over to gameplay."""
    blank = 0
    for step in range(limit):
        nd.press(pb, "a")
        nd.settle(pb, max_rounds=30)
        if nd.text_tiles(pb) is None:
            blank += 1
            if blank >= 3:
                return step
        else:
            blank = 0
    return limit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", action="store_true")
    ap.add_argument("--button", default="left")
    ap.add_argument("--steps", type=int, default=12)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    rom = nd.ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc" if args.vanilla \
        else nd.ROOT / "build" / "topnd_en.gbc"
    pb = nd.new_emulator(rom)
    nd.boot(pb)
    step = advance_intro(pb)
    print(f"intro dismissed after {step + 1} A presses")
    pb.screen.image.save(OUT / f"{'jp' if args.vanilla else 'en'}_base.png")

    for i in range(args.steps):
        nd.press(pb, args.button, hold=4)
        nd.settle(pb, max_rounds=20)
        name = f"{'jp' if args.vanilla else 'en'}_{args.button}_{i:02d}.png"
        pb.screen.image.save(OUT / name)
        tiles = nd.text_tiles(pb)
        print(f"  step {i:2d}: {name}  text={'yes' if tiles else 'no'}")
    pb.stop(save=False)
    print("frames in", OUT)


if __name__ == "__main__":
    main()
