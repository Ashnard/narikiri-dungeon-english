"""wrap_bisect2.py: find the exact instruction that sets the line length.

`wrap_bulk.py` established that patching every `LD C,0x10` (0E 10) in the ROM changes the prologue's first line from 16
glyphs to 18, so one of those sites is the wrap. This patches them in halves and reports which half still moves the
wrap, narrowing to a single address.

    python -X utf8 tools/research/wrap_bisect2.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

BASE = ROOT / "build" / "topnd_en.gbc"
TRIAL = ROOT / "build" / "bisect.gbc"
OUT = ROOT / "work" / "bisect"
PATTERN = bytes([0x0E, 0x10])
NEW = bytes([0x0E, 0x12])


def line1_tiles(pb):
    tm = pb.tilemap_background
    return [tm.tile_identifier(c, 14) for c in range(2, 22)]


def test(offsets):
    """Patch these offsets; return the number of glyph tiles on prologue line 1, or None if it did not render."""
    data = bytearray(BASE.read_bytes())
    for off in offsets:
        data[off:off + 2] = NEW
    TRIAL.write_bytes(bytes(data))
    pb = nd.new_emulator(TRIAL)
    try:
        nd.open_prologue(pb)
        nd.settle(pb, max_rounds=40)
        tiles = line1_tiles(pb)
        return sum(1 for t in tiles if t not in (0x100, 0x00))
    except Exception:
        return None
    finally:
        try:
            pb.stop(save=False)
        except Exception:
            pass


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = BASE.read_bytes()
    sites, i = [], 0
    while True:
        i = data.find(PATTERN, i)
        if i < 0:
            break
        sites.append(i)
        i += 1
    print(f"{len(sites)} LD C,0x10 site(s)")

    base = test([])
    print(f"baseline line 1 glyphs: {base}")

    lo, hi = 0, len(sites)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        n = test(sites[lo:mid])
        if n is not None and n > (base or 0):
            hi = mid
            print(f"  sites[{lo}:{mid}] -> {n} glyphs, wrap moved; narrowing to this half")
        else:
            lo = mid
            print(f"  sites[{lo}:{hi}] -> {n} glyphs, no move; narrowing to the other half")
    print(f"\nwrap site: {sites[lo]:#06x} (bank {sites[lo] // 0x4000})")


if __name__ == "__main__":
    main()
