"""probe_wram_text.py: decode the text the engine has copied into WRAM.

The stream pointer 0xC748 points into WRAM (0xC7xx), not ROM: the engine copies the message into a RAM buffer and renders
from there. So the buffer holds the message's exact codes, which can be decoded and then matched back to a ROM address.

    python -X utf8 tools/research/probe_wram_text.py --a-presses 5
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402
import charmap_solved as pc  # noqa: E402

LO, HI = 0xC700, 0xC900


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
    ap.add_argument("--a-presses", type=int, default=5)
    args = ap.parse_args()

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
        buf = bytes(pb.memory[0, a] for a in range(LO, HI))
        print(f"\n=== A{i:02d}")
        # print runs of >=6 bytes that decode to text containing kana
        pos = 0
        while pos < len(buf):
            nxt = buf.find(b"\x00", pos)
            if nxt < 0:
                nxt = len(buf)
            run = buf[pos:nxt]
            text = pc.decode(run, 0) if run else ""
            if len(run) >= 6 and any("\u3040" <= ch <= "\u30ff" for ch in text):
                print(f"  {LO + pos:#06X} ({len(run):3d}): {text!r}")
            pos = nxt + 1

    pb.stop(save=False)


if __name__ == "__main__":
    main()
