"""walk_rooms.py: walk the starting house with sustained input and record every screen.

Single taps do not cross a door tile and do not survive a dialogue box, which is why earlier probes only cycled the same
few animation frames. This holds a direction for many frames and taps A between moves to dismiss any box, saving a
screenshot each cycle so a room transition (or a wrongly loaded battle) is visible and attributable to a step.

Run it twice - once against the English build, once against the untouched Japan dump - and compare: a screen that
differs between the two is the bug.

    python -X utf8 tools/research/walk_rooms.py --rom build --button left --cycles 10
    python -X utf8 tools/research/walk_rooms.py --rom jp   --button left --cycles 10
"""
import argparse
import hashlib
from pathlib import Path

import nd

STATES = nd.ROOT / "work" / "states"
OUT = nd.ROOT / "work" / "rooms"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="build", choices=["build", "jp"])
    ap.add_argument("--state", default="en", help="gameplay_<state>.state in work/states")
    ap.add_argument("--button", default="left")
    ap.add_argument("--cycles", type=int, default=10)
    ap.add_argument("--hold", type=int, default=24)
    ap.add_argument("--a-every", type=int, default=0,
                    help="tap A every N cycles to dismiss a box; 0 disables it, because A in front of furniture "
                         "re-triggers the interaction and that is what stalled every earlier walk")
    args = ap.parse_args()

    rom = (nd.ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
           if args.rom == "jp" else nd.ROOT / "build" / "topnd_en.gbc")
    pb = nd.new_emulator(rom)
    # state is RAM only, so it can be loaded into either cartridge
    with open(STATES / f"gameplay_{args.state}.state", "rb") as fh:
        pb.load_state(fh)

    OUT.mkdir(parents=True, exist_ok=True)
    for cycle in range(args.cycles + 1):
        img = pb.screen.image
        digest = hashlib.sha1(img.tobytes()).hexdigest()[:10]
        path = OUT / f"{args.rom}_{args.button}_{cycle:02d}.png"
        img.save(path)
        print(f"cycle {cycle:02d} {digest} {path.name}")
        if cycle == args.cycles:
            break
        # move with a sustained hold; only tap A when explicitly asked to
        if args.a_every and cycle % args.a_every == 0:
            nd.press(pb, "a")
            nd.settle(pb)
        pb.button_press(args.button.upper())
        for _ in range(args.hold):
            pb.tick(1, True)
        pb.button_release(args.button.upper())
        nd.settle(pb)
    pb.stop(save=False)


if __name__ == "__main__":
    main()
