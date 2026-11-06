"""probe_dio.py: walk to Dio's room, open chests, and capture the text that appears.

Rather than guessing which ROM strings are the chest messages, this drives the game there and screenshots each step, so
the Japanese shown on screen can be matched back to an address afterwards.

    python -X utf8 tools/research/probe_dio.py --state work/repro/after_intro.state
"""
import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

OUT = ROOT / "work" / "dio"


def walk(pb, button, frames):
    pb.button_press(button.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(6):
        pb.tick(1, True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(ROOT / "build" / "topnd_en.gbc"),
                    help="default is the English build: nd.new_emulator() defaults to the Japanese dump")
    ap.add_argument("--state", default=str(ROOT / "work" / "repro" / "after_intro.state"))
    ap.add_argument("--down", type=int, default=4)
    ap.add_argument("--left", type=int, default=10)
    ap.add_argument("--a-presses", type=int, default=12)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    for _ in range(args.down):
        walk(pb, "down", 18)
    for _ in range(args.left):
        walk(pb, "left", 18)
    pb.screen.image.save(OUT / "01_room.png")
    print("room captured")

    for i in range(args.a_presses):
        nd.press(pb, "a")
        for _ in range(20):
            pb.tick(1, True)
        pb.screen.image.save(OUT / f"02_a{i:02d}.png")
        std = float(np.asarray(pb.screen.ndarray).std())
        print(f"  A press {i}: std={std:.1f}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
