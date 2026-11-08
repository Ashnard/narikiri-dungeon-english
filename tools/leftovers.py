"""leftovers.py: list every run of Japanese text still in the build, so nothing is missed by eye.

The translation works from extracted rows, and a few strings slipped through: the extractor splits a message at the 0x01
control, so `アルカナカード` (the prefix before the split) was never a row and stayed Japanese while the rest of the
sentence became `GOT ARCANA CARD。`. This scans the built ROM for runs of kana/punctuation codes and prints them with
their file offset, so the leftovers can be listed and fixed as a batch.

    python -X utf8 tools/leftovers.py                 # all runs of 3+ glyphs
    python -X utf8 tools/leftovers.py --min 2         # shorter runs too
    python -X utf8 tools/leftovers.py --jp            # report what is still Japanese vs the dump
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

# Kana and Japanese punctuation in the solved table. Codes outside these ranges are ASCII letters, digits, controls or
# graphics, so a run of them inside a text area is a leftover.
JP_CODES = {code for code, ch in cs.CMAP.items()
            if isinstance(code, int) and isinstance(ch, str) and len(ch) == 1
            and (0x5F <= ord(ch) <= 0x9F or ch in "。、・「」『』ー…")} 
# the game's kana block starts at 0x60; codes above 0xA5 are the ASCII/punctuation half
KANA = {c for c in JP_CODES if 0x60 <= (c & 0xFF) <= 0xA0 or cs.CMAP.get(c) in "。、・「」『』ー…"}
KANA = {c for c in KANA if isinstance(c, int)}


def decode_run(data):
    return "".join(cs.CMAP.get(b, "?") for b in data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=3)
    ap.add_argument("--limit", type=int, default=60)
    args = ap.parse_args()

    build = BUILD.read_bytes()
    dump = ROM.read_bytes()
    runs = []
    i = 0
    while i < len(build):
        if build[i] in KANA:
            j = i
            while j < len(build) and build[j] in KANA:
                j += 1
            if j - i >= args.min:
                runs.append((i, build[i:j]))
            i = j
        else:
            i += 1
    print(f"{len(runs)} run(s) of {args.min}+ Japanese glyph(s)")
    for off, data in runs[:args.limit]:
        same = dump[off:off + len(data)] == data
        print(f"  {off:#07x} {'(same as dump)' if same else '(differs from dump)'} "
              f"{len(data):2d} {decode_run(data)!r}")


if __name__ == "__main__":
    main()
