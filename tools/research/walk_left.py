"""walk_left.py: reproduce the reported soft lock from a saved gameplay state.

The user said the English build soft-locks entering the room on the left of the starting house. This loads a saved
state, taps LEFT once per step, saves a frame each time and prints a screen hash plus whether the screen changed at
all. A soft lock shows as: the screen stops changing while the game still accepts (and ignores) input.

    python -X utf8 tools/research/walk_left.py --state en
    python -X utf8 tools/research/walk_left.py --state jp     # same walk on the untouched dump
"""
import argparse
import hashlib

import nd

STATES = nd.ROOT / "work" / "states"
OUT = nd.ROOT / "work" / "walk"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="en")
    ap.add_argument("--button", default="left")
    ap.add_argument("--steps", type=int, default=14)
    ap.add_argument("--clear", type=int, default=0,
                    help="press A this many times first (nd.text_tiles cannot tell a window from the map)")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    # The savestate must be loaded into the SAME ROM it was taken from: a state restores RAM but not the ROM, so
    # loading an English state into the Japan dump renders Japanese straight out of the cartridge. That mismatch
    # looked exactly like an untranslated string and cost a detour.
    rom = (nd.ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc" if args.state == "jp"
           else nd.ROOT / "build" / "topnd_en.gbc")
    pb = nd.new_emulator(rom)
    with open(STATES / f"gameplay_{args.state}.state", "rb") as fh:
        pb.load_state(fh)

    # A message box swallows movement input. `nd.text_tiles` cannot be used to detect one: it reads BG rows 14 and 16,
    # which show the *map* when no window is drawn, so "box open" is always true in a room and the earlier probe never
    # walked at all. Pressing A a fixed number of times past the tutorial is reliable; the caller chooses the count.
    for _ in range(args.clear):
        nd.press(pb, "a")
        nd.settle(pb, max_rounds=20)
    print(f"pressed A {args.clear} time(s); now walking {args.button}")

    prev = None
    for i in range(args.steps):
        nd.press(pb, args.button, hold=8)
        for _ in range(40):
            pb.tick(1, True)
        img = pb.screen.image
        digest = hashlib.sha256(img.tobytes()).hexdigest()[:8]
        name = f"{args.state}_{args.button}_{i:02d}.png"
        img.save(OUT / name)
        marker = "same" if digest == prev else "changed"
        print(f"  step {i:2d}  {digest}  {marker}  {name}")
        prev = digest
    pb.stop(save=False)
    print("frames in", OUT)


if __name__ == "__main__":
    main()
