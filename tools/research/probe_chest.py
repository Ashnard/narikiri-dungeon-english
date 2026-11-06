"""probe_chest.py: find the chest message by reading the tile map after each interaction.

Byte searches have not located the string the chest actually draws, so this reads it off the screen instead: after every
A press the background map is decoded (tile = code + 0x9F) and any row containing kana is printed with its raw codes.
The codes of the item message are what identify its ROM address.

    python -X utf8 tools/research/probe_chest.py
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402
import charmap_solved as pc  # noqa: E402


def walk(pb, button, frames=18):
    pb.button_press(button.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(6):
        pb.tick(1, True)


def map_text(pb):
    """Every row of the background map that decodes to something with kana in it."""
    rows = []
    for row in range(18):
        codes = bytes((pb.memory[0, 0x9800 + row * 32 + c] - 0x9F) & 0xFF for c in range(32))
        text = pc.decode(codes, 0)
        if any("\u3040" <= ch <= "\u30ff" for ch in text):
            rows.append((row, codes, text))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(ROOT / "build" / "topnd_en.gbc"))
    ap.add_argument("--state", default=str(ROOT / "work" / "repro" / "after_intro.state"))
    args = ap.parse_args()

    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    # the user's route to the room, then probe the tiles below and beside the player
    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    plan = [("a", 0)]
    for direction in ("down", "down", "right", "right", "up", "left"):
        plan.append((direction, 1))
        plan.append(("a", 0))

    for step, (what, _n) in enumerate(plan):
        if what == "a":
            nd.press(pb, "a")
            for _ in range(30):
                pb.tick(1, True)
            rows = map_text(pb)
            print(f"--- step {step}: A press")
            for row, codes, text in rows:
                print(f"    row {row:2d}: {codes.hex()}")
                print(f"          {text!r}")
            pb.screen.image.save(ROOT / "work" / "chest" / f"a_{step:02d}.png")
        else:
            walk(pb, what)

    pb.stop(save=False)


if __name__ == "__main__":
    main()
