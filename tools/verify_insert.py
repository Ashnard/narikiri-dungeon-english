"""verify_insert.py: does the build contain only the bytes the inserter intends?

Diffing against the original dump is too blunt, because many banks hold text in regions the region map does not declare,
so legitimate translations look like corruption. The precise test is to replay the inserter against the original dump,
collect exactly the byte ranges it means to write (text plus terminator), and then check that the shipped build differs
from the dump ONLY inside those ranges (plus the two header checksums).

Anything else is a stray edit - a leftover experiment, a repoint that moved a pointer, or a script byte translated by
mistake - and that is the class of bug that makes a room transition load a battle.

    python -X utf8 tools/verify_insert.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import insert  # noqa: E402

ORIG = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

# the two header checksums, which the build recomputes on purpose
ALLOWED_EXTRA = range(0x14D, 0x150)


def main():
    data = ORIG.read_bytes()
    build = BUILD.read_bytes()
    rows = insert.load_translations()
    _, report = insert.apply(data, rows, check_only=False)
    print(f"{len(report)} translations applied")

    intended = bytearray(len(data))
    for addr, length, used, _en in report:
        for i in range(addr, addr + used + 1):        # text + terminator
            intended[i] = 1
    for i in ALLOWED_EXTRA:
        intended[i] = 1

    differs = [i for i in range(len(data)) if data[i] != build[i]]
    stray = [i for i in differs if not intended[i]]
    print(f"{len(differs)} bytes differ from the dump; {len(stray)} are not intended by the inserter")

    if not stray:
        print("clean: every difference is a translation byte or a checksum")
        return

    def runs(idxs):
        out = []
        for i in idxs:
            if out and i == out[-1][1]:
                out[-1][1] = i + 1
            else:
                out.append([i, i + 1])
        return out

    print("\nstray edits (each is a bug unless deliberate):")
    for lo, hi in runs(stray)[:40]:
        bank = lo // 0x4000
        print(f"  {lo:#08X}-{hi:#08X} ({hi - lo:3d} bytes, bank {bank:3d}) "
              f"dump={data[lo:min(hi, lo + 10)].hex()} build={build[lo:min(hi, lo + 10)].hex()}")
    if len(runs(stray)) > 40:
        print(f"  ... {len(runs(stray)) - 40} more")


if __name__ == "__main__":
    main()
