"""wrap_bisect.py: find the line-wrap constant by bisecting over bytes that could hold it.

Bulk-patching instruction pairs did not move the wrap, which suggests the limit is data or is reached through a table.
This takes a different tack: patch every byte equal to the old limit inside an address range, rebuild, and read the
prologue's first line back from the tile map. If the line gets longer, the constant is in that range, and the range can
be halved until one byte remains.

The prologue types at boot, so each trial needs no navigation - but each trial is a full build, so ranges are halved.

    python -X utf8 tools/research/wrap_bisect.py --from 0x118000 --to 0x11C000
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

BASE_ROM = ROOT / "build" / "topnd_en.gbc"
TRIAL = ROOT / "build" / "wrapbisect.gbc"
OUT = ROOT / "work" / "bisect"
OLD, NEW = 0x10, 0x12
WANT = 18          # the prologue test string is 18 characters, so a moved wrap shows 18 tiles on line 1


def line1(pb):
    tm = pb.tilemap_background
    return [tm.tile_identifier(c, 14) for c in range(2, 22)]


def measure(rom):
    """Number of glyph tiles on prologue line 1, or None when the scene does not render."""
    pb = nd.new_emulator(rom)
    try:
        nd.open_prologue(pb)
        nd.settle(pb, max_rounds=40)
        tiles = line1(pb)
        pb.screen.image.save(OUT / f"{rom.stem}.png")
        filled = [t for t in tiles if t not in (0x100, 0x00)]
        return len(filled)
    except Exception:
        return None
    finally:
        try:
            pb.stop(save=False)
        except Exception:
            pass


def trial(offsets, label):
    data = bytearray(BASE_ROM.read_bytes())
    for off in offsets:
        data[off] = NEW
    TRIAL.write_bytes(bytes(data))
    count = measure(TRIAL)
    print(f"  {label}: patched {len(offsets)} byte(s) -> line 1 has {count} tile(s)")
    return count


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="lo", default="0x118000")
    ap.add_argument("--to", dest="hi", default="0x11C000")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    baseline = measure(BASE_ROM)
    print(f"baseline: line 1 has {baseline} tile(s) (want {WANT} for a wrap at 18)")

    data = BASE_ROM.read_bytes()
    lo, hi = int(args.lo, 0), int(args.hi, 0)
    candidates = [i for i in range(lo, min(hi, len(data))) if data[i] == OLD]
    print(f"{len(candidates)} byte(s) equal {OLD:#04x} in {lo:#06x}..{hi:#06x}")

    result = trial(candidates, "whole range")
    if result is None:
        print("the game did not render with the whole range patched - narrow the range by hand and rerun")
    elif result != baseline:
        print("the wrap moved: bisect this range")
    else:
        print("no change: the constant is not a plain byte in this range")


if __name__ == "__main__":
    main()
