"""route_test.py: the reported repro - 3 steps down, then right until the room transitions.

The failure is intermittent ("sometimes it can lead you to another random room"), so one run proves little: this repeats
the route with slight timing jitter and records, for each attempt, the resulting screen hash plus any persistent blank.
Running the same attempts against the vanilla dump gives the reference for "which room should we have reached".

    python -X utf8 tools/research/route_test.py --state work/repro/after_intro.state --attempts 6
    python -X utf8 tools/research/route_test.py --rom work/bisect/vanilla.gbc --state work/repro/after_intro.state
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

OUT = ROOT / "work" / "route"
BLANK_STD = 2.0
PERSIST = 60


def std(pb):
    return float(np.asarray(pb.screen.ndarray).std())


def digest(pb):
    return hashlib.sha1(np.asarray(pb.screen.ndarray).tobytes()).hexdigest()[:10]


def step(pb, button, hold, settle):
    pb.button_press(button.upper())
    for _ in range(hold):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(settle):
        pb.tick(1, True)


def run_attempt(pb, step_hold, step_settle, right_max, jitter):
    """3 steps down, then hold right until the screen changes substantially. Returns a dict of findings."""
    state = {"blank_run": 0, "blank_max": 0}

    def tick(n=1):
        for _ in range(n):
            pb.tick(1, True)
            if std(pb) < BLANK_STD:
                state["blank_run"] += 1
                state["blank_max"] = max(state["blank_max"], state["blank_run"])
            else:
                state["blank_run"] = 0

    for i in range(3):
        pb.button_press("DOWN")
        tick(step_hold + (jitter if i == 2 else 0))
        pb.button_release("DOWN")
        tick(step_settle)

    before = digest(pb)
    pb.button_press("RIGHT")
    moved = None
    for f in range(right_max):
        tick(1)
        d = digest(pb)
        if d != before and f > 8:
            moved = f
        if state["blank_max"] >= PERSIST:
            break
    pb.button_release("RIGHT")
    tick(30)
    return {
        "screen_before_right": before,
        "frames_to_change": moved,
        "blank_max": state["blank_max"],
        "hash": digest(pb),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=None)
    ap.add_argument("--state", default=str(ROOT / "work" / "repro" / "after_intro.state"))
    ap.add_argument("--attempts", type=int, default=6)
    ap.add_argument("--step-hold", type=int, default=18)
    ap.add_argument("--step-settle", type=int, default=6)
    ap.add_argument("--right-max", type=int, default=400)
    ap.add_argument("--tag", default="en")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    rom = Path(args.rom) if args.rom else ROOT / "build" / "topnd_en.gbc"
    results = []
    for attempt in range(args.attempts):
        pb = nd.new_emulator(rom)
        with open(args.state, "rb") as fh:
            pb.load_state(fh)
        jitter = attempt * 2                      # vary the last step's timing a little each attempt
        res = run_attempt(pb, args.step_hold, args.step_settle, args.right_max, jitter)
        res["attempt"] = attempt
        res["jitter"] = jitter
        pb.screen.image.save(OUT / f"{args.tag}_attempt{attempt:02d}.png")
        pb.stop(save=False)
        results.append(res)
        print(f"attempt {attempt}: blank_max={res['blank_max']:3d} changed_at={str(res['frames_to_change']):>4} "
              f"hash={res['hash']}")

    hashes = {r["hash"] for r in results}
    print(f"\n{len(hashes)} distinct end screens across {len(results)} attempts")
    if len(hashes) > 1:
        print("routes do not all end in the same room - that is the reported randomness")
    (OUT / f"{args.tag}_results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
