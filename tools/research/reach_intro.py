"""reach_intro.py: how far does the game get, and where does the plain-text dialogue appear on screen?

Bank 39 holds plain 0x00-terminated dialogue ("おかえりなさい。", "こいつかい? ...") - the scene where the twins are
found. That scene is the verification target for the first translated build: if it renders in English there, the
inserter works end to end.

This walks the game forward from the title, saving a frame every few A presses, so the scene order is known.
"""
from pathlib import Path

import nd

OUT = nd.ROOT / "work" / "reach"
OUT.mkdir(parents=True, exist_ok=True)


def main():
    pb = nd.new_emulator()
    nd.open_prologue(pb)
    nd.settle(pb)
    frames = []
    for step in range(40):
        img = pb.screen.image
        path = OUT / f"s{step:02d}.png"
        img.save(path)
        tiles = nd.text_tiles(pb)
        frames.append((step, path.name, len([t for t in tiles or [] if t not in (0x100, 0)])))
        nd.press(pb, "a")
        nd.settle(pb, max_rounds=40)
    for step, name, n in frames:
        print(f"  step {step:2d}: {name}  text cells={n}")
    pb.stop(save=False)
    print("frames in", OUT)


if __name__ == "__main__":
    main()
