"""free_space.py: find ROM space for a trampoline, and look at a routine before hooking it.

Hooking a routine needs two things: somewhere to put the hook, and the exact bytes of the routine's first
instructions. Bank 0 is always mapped, so a trampoline there is callable from anywhere - this lists runs of filler
bytes in bank 0 big enough for a handful of instructions.

    python -X utf8 tools/research/free_space.py --min 24
    python -X utf8 tools/research/free_space.py --show 0x0A64
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import disasm  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=24)
    ap.add_argument("--show", default=None, help="disassemble from this CPU address")
    ap.add_argument("--count", type=int, default=10)
    args = ap.parse_args()

    data = disasm.ROM.read_bytes()

    if args.show:
        # a CPU address in bank 0 is the file offset
        pc = int(args.show, 0)
        for _ in range(args.count):
            length, text = disasm.instr(data, pc)
            print(f"{pc:04X}  {data[pc:pc + length].hex(' '):<9} {text}")
            pc += max(1, length)
        return

    runs = []
    i = 0
    while i < 0x4000:
        b = data[i]
        j = i
        while j < 0x4000 and data[j] == b:
            j += 1
        if j - i >= args.min and b in (0x00, 0xFF):
            runs.append((i, j - i, b))
        i = j if j > i else i + 1
    runs.sort(key=lambda t: -t[1])
    print(f"{len(runs)} run(s) of >= {args.min} filler bytes in bank 0:")
    for off, length, fill in runs[:10]:
        print(f"   0x{off:04X}  {length:4d} bytes of {fill:#04x}")


if __name__ == "__main__":
    main()
