"""find_raw.py: search the ROM for a raw byte pattern given as hex, and decode the surrounding string.

Used when the charmap-based phrase search fails (a line may mix text with literal ASCII, or use codes the reverse map
gets wrong). Example, the Dio room line seen on screen "ここは、DIOのへや です。":

    ここは、      = ba ba ca 01
    DIO           = 44 49 4f

    python3 find_raw.py 0x00000000 --pattern babaca0144494f
    python3 tools/research/find_raw.py --pattern babaca0144494f
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import insert  # noqa: E402
import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pattern", required=True, help="hex bytes to search for")
    ap.add_argument("--limit", type=int, default=10)
    args = ap.parse_args()

    pat = bytes.fromhex(args.pattern)
    data = ROM.read_bytes()
    print(f"pattern {pat.hex()} ({len(pat)} bytes)")
    shown = 0
    start = 0
    while shown < args.limit:
        idx = data.find(pat, start)
        if idx < 0:
            break
        start = idx + 1
        lo = data.rfind(b"\x00", max(0, idx - 300), idx)
        lo = lo + 1 if lo >= 0 else idx
        hi = data.find(b"\x00", idx)
        raw = data[lo:hi] if hi > 0 else data[lo:lo + 60]
        print(f"  match at {idx:#08X}; string {lo:#08X} bank {lo // 0x4000} len {len(raw)}")
        print(f"    {raw.hex()}")
        print(f"    {pc.decode(raw, 0)!r}")
        shown += 1
    if shown == 0:
        print("  no match")


if __name__ == "__main__":
    main()
