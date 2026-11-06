"""repro_blank.py: reproduce the blank-screen bug headlessly in PyBoy.

The bug: after a room transition the screen goes blank and the game restarts into the prologue. It appeared in the English
build (15/60 and 28/38 blank frames across two recordings) and never on the Japan dump (0/60).

This boots the ROM, advances past the prologue with the documented A-mash, then walks around at random while recording
every input, checking each frame for a blank screen. When the oracle fires it writes the input log, so the failure can be
replayed deterministically afterwards - which is what makes bisecting builds possible.

    python -X utf8 tools/research/repro_blank.py --budget 60000 --seed 1
"""
import argparse
import json
import random
from pathlib import Path

import numpy as np

import nd

OUT = nd.ROOT / "work" / "repro"


def screen_std(pb):
    return float(np.asarray(pb.screen.ndarray).std())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=None)
    ap.add_argument("--presses", type=int, default=620)
    ap.add_argument("--budget", type=int, default=60000, help="frames of random walking")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--check-every", type=int, default=1)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    tag = args.out or f"seed{args.seed}"
    rom = Path(args.rom) if args.rom else nd.ROOT / "build" / "topnd_en.gbc"
    pb = nd.new_emulator(rom)

    print(f"booting {rom.name}")
    for _ in range(args.presses):
        nd.press(pb, "a")
        for _ in range(20):
            pb.tick(1, True)
    pb.screen.image.save(OUT / f"{tag}_start.png")
    print(f"after {args.presses} A presses, std={screen_std(pb):.2f}")

    rng = random.Random(args.seed)
    inputs = []
    frame = 0
    run = 0
    longest = 0
    # A white flash is normal here: rooms fade for ~21 frames, and the untouched Japan dump fades identically. Only a
    # persistent blank (the reported fault) is interesting, so the oracle is a run of consecutive blank frames.
    PERSIST = 60
    while frame < args.budget:
        button = rng.choice(["left", "right", "up", "down"])
        hold = rng.randint(10, 40)
        inputs.append([frame, button, hold])
        pb.button_press(button.upper())
        for _ in range(hold):
            pb.tick(1, True)
            frame += 1
            if screen_std(pb) < 2.0:
                run += 1
                longest = max(longest, run)
                if run >= PERSIST:
                    pb.screen.image.save(OUT / f"{tag}_blank_{frame}.png")
                    (OUT / f"{tag}_inputs.json").write_text(json.dumps(inputs, indent=1), encoding="utf-8")
                    print(f"PERSISTENT BLANK at frame {frame} (run={run}) -> {OUT / (tag + '_blank_' + str(frame) + '.png')}")
                    pb.stop(save=False)
                    return
            else:
                run = 0
        pb.button_release(button.upper())
        if rng.random() < 0.35:
            nd.press(pb, "a")
            frame += 8

    pb.screen.image.save(OUT / f"{tag}_end.png")
    print(f"no persistent blank in {args.budget} frames (longest run {longest})")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
