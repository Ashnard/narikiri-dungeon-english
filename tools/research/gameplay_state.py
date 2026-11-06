"""gameplay_state.py: reach the first playable frame once, and save a savestate so every later test is cheap.

Getting from boot into the starting house takes ~420 A presses (credits, prologue, title, a scene). Re-running that for
every navigation test is minutes of emulation, so do it once and write `work/states/gameplay.state`.

    python -X utf8 tools/research/gameplay_state.py                # English build -> work/states/gameplay_en.state
    python -X utf8 tools/research/gameplay_state.py --vanilla      # Japan dump  -> work/states/gameplay_jp.state
"""
import argparse
from pathlib import Path

import nd

STATES = nd.ROOT / "work" / "states"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", action="store_true")
    ap.add_argument("--presses", type=int, default=420)
    args = ap.parse_args()

    STATES.mkdir(parents=True, exist_ok=True)
    tag = "jp" if args.vanilla else "en"
    rom = (nd.ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc" if args.vanilla
           else nd.ROOT / "build" / "topnd_en.gbc")
    pb = nd.new_emulator(rom)
    nd.boot(pb)
    for _ in range(args.presses):
        nd.press(pb, "a")
        for _ in range(20):
            pb.tick(1, True)
    state = STATES / f"gameplay_{tag}.state"
    # PyBoy 2.9 wants a file object, not a path string
    with open(state, "wb") as fh:
        pb.save_state(fh)
    pb.screen.image.save(STATES / f"gameplay_{tag}.png")
    print("saved", state)
    pb.stop(save=False)


if __name__ == "__main__":
    main()
