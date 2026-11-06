"""dismiss_probe.py: press A from a savestate and screenshot every press, so the moment control returns is visible.

The opening scene runs to several message pages and the dialogue box keeps focus until the last one closes; while it is
open, movement input is ignored. This exists because "press A a few times then walk" silently walked *through* the
scene (the A presses advanced it), which made a plain LEFT test look like a frozen game.

Prints, per press, the screen hash and whether the text box is still open.

    python -X utf8 tools/research/dismiss_probe.py --state en --presses 16
"""
import argparse
import hashlib

import nd

STATES = nd.ROOT / "work" / "states"
OUT = nd.ROOT / "work" / "dismiss"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="en")
    ap.add_argument("--presses", type=int, default=16)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    rom = (nd.ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc" if args.state == "jp"
           else nd.ROOT / "build" / "topnd_en.gbc")
    pb = nd.new_emulator(rom)
    with open(STATES / f"gameplay_{args.state}.state", "rb") as fh:
        pb.load_state(fh)

    for i in range(args.presses):
        nd.settle(pb, max_rounds=30)
        box = nd.text_tiles(pb) is not None
        img = pb.screen.image
        digest = hashlib.sha256(img.tobytes()).hexdigest()[:8]
        name = f"{args.state}_{i:02d}.png"
        img.save(OUT / name)
        print(f"  press {i:2d}  {digest}  box={'open' if box else 'CLOSED'}  {name}")
        if not box:
            # one more press to confirm the scene really ended, then stop
            nd.press(pb, "a")
            nd.settle(pb, max_rounds=30)
            still = nd.text_tiles(pb) is not None
            print(f"    after one more press: box={'open' if still else 'CLOSED'}")
            if not still:
                break
            continue
        nd.press(pb, "a")
    pb.stop(save=False)
    print("frames in", OUT)


if __name__ == "__main__":
    main()
