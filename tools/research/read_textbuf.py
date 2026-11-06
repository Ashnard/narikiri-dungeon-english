"""read_textbuf.py: decode the on-screen text from WRAM, to identify an untranslated line's address.

Screenshots show there is Japanese text but not which ROM string produced it. The text engine copies the current line into
a WRAM buffer (0xC74A, found in earlier reverse engineering), so decoding that buffer after an interaction gives the
exact bytes the game drew; searching the ROM for those bytes then yields the address.

    python -X utf8 tools/research/read_textbuf.py --down 4 --left 10 --a-presses 8
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402
import charmap_solved as pc  # noqa: E402

OUT = ROOT / "work" / "dio"
BUFFER = 0xC74A
SPAN = 48


def read_buffer(pb):
    return bytes(pb.memory[0, BUFFER + i] for i in range(SPAN))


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

    OUT.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator()
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    for _ in range(args.down):
        walk(pb, "down")
    for _ in range(args.left):
        walk(pb, "left")

    for i in range(args.a_presses):
        nd.press(pb, "a")
        for _ in range(24):
            pb.tick(1, True)
        raw = read_buffer(pb)
        end = raw.find(b"\x00")
        shown = raw[:end] if end >= 0 else raw
        print(f"A{i:02d}: {shown.hex():<70} {pc.decode(shown, 0)!r}")
        pb.screen.image.save(OUT / f"tb_{i:02d}.png")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
