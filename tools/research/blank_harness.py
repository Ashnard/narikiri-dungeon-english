"""blank_harness.py: reusable headless reproducer + variant builder for the blank-screen bug.

The bug is deterministic in PyBoy: boot, mash A past the prologue, then replay a recorded walk and the screen goes blank
(std exactly 0.00) at a fixed frame. That makes it usable as a bisect oracle: build a ROM with some translations
reverted, replay the same walk, and ask whether it still blanks.

Two things are shared by every test:
  * `reach_gameplay` - the A-mash, optionally cached as a PyBoy savestate so each variant only pays for the replay;
  * `replay` - runs the recorded (frame, button, hold) log and returns the blank frame (or None).

    python -X utf8 tools/research/blank_harness.py --save-state work/repro/after_intro.state
    python -X utf8 tools/research/blank_harness.py --rom work/bisect/bank02.gbc --state work/repro/after_intro.state
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402

ORIGINAL = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
INPUTS = ROOT / "work" / "repro" / "seed1_inputs.json"
BLANK_STD = 2.0


def screen_std(pb):
    return float(np.asarray(pb.screen.ndarray).std())


def reach_gameplay(pb, presses=620):
    for _ in range(presses):
        nd.press(pb, "a")
        for _ in range(20):
            pb.tick(1, True)


def replay(pb, inputs, check_every=1):
    """Run a recorded input log.

    Returns (first_blank_frame, longest_blank_run). Presence alone is not a bug: rooms fade to white for a moment, and
    the untouched Japan dump blanks at the same frame as the translated build. What distinguishes the real fault is a
    blank that PERSISTS, so the longest consecutive run is the measurement that matters.
    """
    frame = 0
    first_blank = None
    run = 0
    longest = 0

    def observe(f):
        nonlocal first_blank, run, longest
        if screen_std(pb) < BLANK_STD:
            if first_blank is None:
                first_blank = f
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    for start, button, hold in inputs:
        # keep the log's frame alignment: if the recorded step starts later, idle first
        while frame < start:
            pb.tick(1, True)
            frame += 1
            if frame % check_every == 0:
                observe(frame)
        pb.button_press(button.upper())
        for _ in range(hold):
            pb.tick(1, True)
            frame += 1
            if frame % check_every == 0:
                observe(frame)
        pb.button_release(button.upper())
    return first_blank, longest


def build_variant(out_path, exclude_banks=(), only_banks=None):
    """Original dump + the translations, minus the excluded banks (or only the listed ones)."""
    import insert

    data = ORIGINAL.read_bytes()
    rows = insert.load_translations()
    if only_banks is not None:
        rows = [r for r in rows if (r[2] // 0x4000) in only_banks]
    elif exclude_banks:
        rows = [r for r in rows if (r[2] // 0x4000) not in exclude_banks]
    buf, _report = insert.apply(data, rows)
    insert.fix_checksum(buf)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(bytes(buf))
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=None)
    ap.add_argument("--inputs", default=str(INPUTS))
    ap.add_argument("--presses", type=int, default=620)
    ap.add_argument("--save-state", default=None, help="write the post-intro state here")
    ap.add_argument("--state", default=None, help="load a post-intro state instead of mashing A")
    args = ap.parse_args()

    rom = Path(args.rom) if args.rom else ROOT / "build" / "topnd_en.gbc"
    pb = nd.new_emulator(rom)

    if args.state:
        with open(args.state, "rb") as fh:
            pb.load_state(fh)
        print(f"state loaded from {args.state}")
    else:
        reach_gameplay(pb, args.presses)
        print(f"reached gameplay after {args.presses} presses; std={screen_std(pb):.2f}")
        if args.save_state:
            Path(args.save_state).parent.mkdir(parents=True, exist_ok=True)
            with open(args.save_state, "wb") as fh:
                pb.save_state(fh)
            print(f"state written to {args.save_state}")

    inputs = json.loads(Path(args.inputs).read_text(encoding="utf-8"))
    first, longest = replay(pb, inputs)
    print(f"RESULT: first_blank={first} longest_blank_run={longest} frames")
    if longest >= 60:
        from PIL import Image
        Image.fromarray(np.asarray(pb.screen.ndarray)).save(ROOT / "work" / "repro" / "last_blank.png")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
