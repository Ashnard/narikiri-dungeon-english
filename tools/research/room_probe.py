"""room_probe.py: reproduce "a room transition loaded a battle" from the saved gameplay state.

Loads the gameplay savestate, then taps a direction repeatedly, saving a PNG after every step and printing a hash per
frame. A transition into a battle is unmistakable on the saved images, and the step number says exactly when it happens,
which is what is needed to map it back to a room script.

    python -X utf8 tools/research/room_probe.py --state en --button down --steps 12
"""
import argparse
import hashlib

import nd

STATES = nd.ROOT / "work" / "states"
OUT = nd.ROOT / "work" / "rooms"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="en")
    ap.add_argument("--button", default="down")
    ap.add_argument("--steps", type=int, default=12)
    ap.add_argument("--clear", type=int, default=0)
    ap.add_argument("--rom", default=None, help="override the ROM (defaults to build/topnd_en.gbc)")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    # A savestate restores RAM but not the ROM, so it must be loaded into the same cartridge it came from: loading an
    # English state into the Japan dump renders Japanese straight out of the cartridge (that mismatch already cost one
    # detour in walk_left.py). Default to the English build.
    from pathlib import Path
    rom = Path(args.rom) if args.rom else nd.ROOT / "build" / "topnd_en.gbc"
    pb = nd.new_emulator(rom)

    with open(STATES / f"gameplay_{args.state}.state", "rb") as fh:
        pb.load_state(fh)

    for _ in range(args.clear):
        nd.press(pb, "a")
        nd.settle(pb)

    tag = f"{args.state}_{args.button}"
    for step in range(args.steps + 1):
        img = pb.screen.image
        path = OUT / f"{tag}_{step:02d}.png"
        img.save(path)
        digest = hashlib.sha1(img.tobytes()).hexdigest()[:10]
        print(f"step {step:02d} {digest} -> {path.name}")
        if step == args.steps:
            break
        nd.press(pb, args.button)
        nd.settle(pb)
    pb.stop(save=False)


if __name__ == "__main__":
    main()
