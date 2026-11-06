"""pc_sample.py: find the text loop by watching where the CPU actually is while text types.

Every static search for the glyph base and the line limit has failed, which is what a computed value looks like: the
engine holds its base and limits in registers or RAM, so the constants never appear in the code. This samples the
program counter while the prologue types, histograms the addresses, and disassembles around the most frequent ones.

One sample per frame is coarse (a frame is ~70k cycles), but a text routine that runs for the whole typing period will
still dominate the histogram, and any address it lands on can be disassembled immediately.

    python -X utf8 tools/research/pc_sample.py --frames 400
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import disasm  # noqa: E402
import nd  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=400)
    ap.add_argument("--top", type=int, default=12)
    args = ap.parse_args()

    pb = nd.new_emulator(disasm.ROM)
    nd.open_prologue(pb)
    # do NOT settle: we want samples while it is still typing
    counts = Counter()
    for _ in range(args.frames):
        pb.tick(1, True)
        counts[pb.register_file.PC] += 1
    pb.stop(save=False)

    data = disasm.ROM.read_bytes()
    print(f"{len(counts)} distinct PC values over {args.frames} frames")
    for pc, n in counts.most_common(args.top):
        print(f"\n=== PC {pc:#06x} seen {n} time(s)")
        start = max(0, pc - 8)
        cur = start
        while cur <= pc + 14:
            length, text = disasm.instr(data, cur)
            mark = " <== sampled" if cur == pc else ""
            print(f"   {cur:06X}  {data[cur:cur + length].hex(' '):<9} {text}{mark}")
            cur += max(1, length)


if __name__ == "__main__":
    main()
