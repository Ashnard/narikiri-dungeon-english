"""route_probe.py: walk a scripted route from a savestate and screenshot every leg.

The reported bug is specific: from the starting house, moving to the LEFT room loads a battle in the English build but not
in the Japan dump. Walking straight left stops at bookshelves, so the door needs a different approach path; this lets a
route like "down:3,left:12" be tried quickly, and saves a PNG per leg so the transition (or the battle) is visible.

    python -X utf8 tools/research/route_probe.py --rom build --route down:3,left:12 --hold 60
    python -X utf8 tools/research/route_probe.py --rom jp    --route down:3,left:12 --hold 60
"""
import argparse
import hashlib
from pathlib import Path

import nd

STATES = nd.ROOT / "work" / "states"
OUT = nd.ROOT / "work" / "rooms"


def parse_route(spec):
    legs = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            button, count = part.split(":", 1)
            legs.append((button, int(count)))
        else:
            legs.append((part, 1))
    return legs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="build", choices=["build", "jp"])
    ap.add_argument("--state", default="en")
    ap.add_argument("--route", default="left:10")
    ap.add_argument("--hold", type=int, default=60)
    ap.add_argument("--tag", default="")
    args = ap.parse_args()

    rom = (nd.ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
           if args.rom == "jp" else nd.ROOT / "build" / "topnd_en.gbc")
    pb = nd.new_emulator(rom)
    with open(STATES / f"gameplay_{args.state}.state", "rb") as fh:
        pb.load_state(fh)

    OUT.mkdir(parents=True, exist_ok=True)
    tag = args.tag or f"{args.rom}_{args.state}"
    step = 0

    def shot(label):
        nonlocal step
        img = pb.screen.image
        name = f"{tag}_{step:02d}_{label}.png"
        img.save(OUT / name)
        print(f"{step:02d} {label:<12} {hashlib.sha1(img.tobytes()).hexdigest()[:10]} {name}")
        step += 1

    shot("start")
    for button, count in parse_route(args.route):
        for i in range(count):
            pb.button_press(button.upper())
            for _ in range(args.hold):
                pb.tick(1, True)
            pb.button_release(button.upper())
            nd.settle(pb)
            shot(f"{button}{i}")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
