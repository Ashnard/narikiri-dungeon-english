"""dump_maps.py: dump both tile maps while a line is displayed, and decode rows to character codes.

The dialogue box is drawn as tiles, so the exact character codes the game emitted can be recovered from VRAM. Two
candidate glyph mappings are tried (tile = code + 0x9F, and the raw tile value), on both maps (0x9800 background and
0x9C00 window), and only rows that decode to kana are printed - so whichever combination is right shows up on its own.

    python -X utf8 tools/research/dump_maps.py --a-presses 3
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402
import charmap_solved as pc  # noqa: E402

MAPS = {"bg": 0x9800, "win": 0x9C00}


def walk(pb, button, frames=18):
    pb.button_press(button.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(6):
        pb.tick(1, True)


def has_kana(text):
    return any("\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff" for ch in text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=str(ROOT / "work" / "repro" / "after_intro.state"))
    ap.add_argument("--down", type=int, default=4)
    ap.add_argument("--left", type=int, default=10)
    ap.add_argument("--a-presses", type=int, default=4)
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
        print(f"\n=== A{i:02d}")
        for name, base in MAPS.items():
            for shift, label in ((0x9F, "tile-0x9F"), (0x00, "tile")):
                hits = []
                for row in range(18):
                    codes = [((pb.memory[0, base + row * 32 + col] - shift) & 0xFF) for col in range(32)]
                    text = pc.decode(bytes(codes), 0)
                    if has_kana(text):
                        hits.append((row, bytes(codes), text))
                for row, codes, text in hits:
                    print(f"  {name} {label} row {row:2d}: {codes.hex()}")
                    print(f"      {text!r}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
