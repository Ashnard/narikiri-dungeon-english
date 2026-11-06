"""read_screen_text.py: recover the exact character codes currently displayed.

Guessing how a line is encoded kept failing (the "コスチュームケース" bytes were not where the charmap said), so this reads
the text out of the tile map instead: the engine draws character `c` as tile `c + 0x9F`, and the dialogue box occupies
map rows 14 and 16 at 0x9800. Converting the tiles back gives the exact byte sequence the game drew, which can then be
searched for in the ROM.

    python -X utf8 tools/research/read_screen_text.py --down 4 --left 10 --a-presses 10
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402
import charmap_solved as pc  # noqa: E402

MAP = 0x9800
FIRST_COL, LAST_COL = 2, 18
ROWS = (14, 16)


def screen_codes(pb):
    codes = []
    for row in ROWS:
        line = []
        for col in range(FIRST_COL, LAST_COL):
            tile = pb.memory[0, MAP + row * 32 + col]
            code = (tile - 0x9F) & 0xFF
            line.append(code)
        codes.append(line)
    return codes


def walk(pb, button, frames=18):
    pb.button_press(button.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(6):
        pb.tick(1, True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=str(ROOT / "work" / "repro" / "after_intro.state"))
    ap.add_argument("--down", type=int, default=4)
    ap.add_argument("--left", type=int, default=10)
    ap.add_argument("--a-presses", type=int, default=10)
    args = ap.parse_args()

    pb = nd.new_emulator()
    with open(args.state, "rb") as fh:
        pb.load_state(fh)
    for _ in range(args.down):
        walk(pb, "down")
    for _ in range(args.left):
        walk(pb, "left")

    seen = set()
    for i in range(args.a_presses):
        nd.press(pb, "a")
        for _ in range(24):
            pb.tick(1, True)
        lines = screen_codes(pb)
        joined = bytes(b for line in lines for b in line)
        text = pc.decode(joined, 0)
        if text in seen:
            continue
        seen.add(text)
        print(f"A{i:02d}: {joined.hex()}")
        print(f"      {text!r}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
