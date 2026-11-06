"""verify_diff.py: prove that the built ROM differs from the original ONLY where it is supposed to.

A room transition loading a battle is the signature of data outside the text regions being overwritten: the game's room
and event tables live in the same banks as the scripts. This tool diffs the build against the source dump and checks
every changed byte against the text regions that the inserter is allowed to touch, plus the handful of code patches that
are deliberate.

    python -X utf8 tools/verify_diff.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as pc  # noqa: E402

ORIG = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"


def ranges_of(indexes):
    """Collapse a sorted list of offsets into (start, end) runs."""
    out = []
    for i in indexes:
        if out and i == out[-1][1]:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return [(a, b) for a, b in out]


def main():
    orig = ORIG.read_bytes()
    build = BUILD.read_bytes()
    if len(orig) != len(build):
        raise SystemExit(f"size mismatch: {len(orig)} vs {len(build)}")

    changed = [i for i in range(len(orig)) if orig[i] != build[i]]
    print(f"{len(changed)} bytes differ between the dump and the build")

    runs = ranges_of(changed)
    print(f"{len(runs)} changed ranges")

    def inside(off):
        for bank, regions in pc.TEXT_REGIONS.items():
            for lo, hi in regions:
                if lo <= off < hi:
                    return True
        return False

    outside = [i for i in changed if not inside(i)]
    print(f"{len(outside)} changed bytes are OUTSIDE the declared text regions")
    if outside:
        print("\nThose are the bytes to explain - each must be a deliberate code patch, or it is corruption:")
        for lo, hi in ranges_of(outside):
            bank = lo // 0x4000
            head = build[lo:min(hi, lo + 8)].hex()
            print(f"  {lo:#08X}-{hi:#08X} ({hi - lo:4d} bytes, bank {bank:3d}) {head}")
    else:
        print("every changed byte is inside a text region - no accidental overwrite")

    # report the largest in-region writes too: a translation longer than its slot can bleed into the next record
    big = [(b - a, a, b) for a, b in ranges_of(changed) if b - a >= 24]
    big.sort(reverse=True)
    print(f"\nlargest changed ranges ({len(big)} of 24+ bytes):")
    for n, a, b in big[:10]:
        print(f"  {n:4d} bytes at {a:#08X} (bank {a // 0x4000:3d})")


if __name__ == "__main__":
    main()
