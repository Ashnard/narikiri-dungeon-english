"""find_callers.py: who calls a given routine, so a draw path can be walked upwards.

The disassembler made one helper readable (bank 70 `0x5740` writes a single tile via `CALL 0x0A64`), but that is a
primitive; the text blitter is whoever calls it with a tile index derived from a character. This finds every
`CALL <target>` in the ROM, prints the bank and a few instructions of context around each, so the caller can be
recognised rather than guessed at.

    python -X utf8 tools/research/find_callers.py --target 0x0A64
    python -X utf8 tools/research/find_callers.py --target 0x5740 --bank 70
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import disasm  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, help="16-bit CPU address as seen from bank 0, e.g. 0x0A64")
    ap.add_argument("--bank", type=int, default=None)
    ap.add_argument("--context", type=int, default=4)
    ap.add_argument("--limit", type=int, default=20)
    args = ap.parse_args()

    data = disasm.ROM.read_bytes()
    target = int(args.target, 0)
    pattern = bytes([0xCD, target & 0xFF, (target >> 8) & 0xFF])

    lo = args.bank * 0x4000 if args.bank is not None else 0
    hi = (args.bank + 1) * 0x4000 if args.bank is not None else len(data)

    hits, i = [], lo
    while True:
        i = data.find(pattern, i, hi)
        if i < 0:
            break
        hits.append(i)
        i += 1

    print(f"{len(hits)} CALL {target:#06x} site(s)"
          + (f" in bank {args.bank}" if args.bank is not None else ""))
    for h in hits[:args.limit]:
        bank = h // 0x4000
        print(f"\n--- call at {h:06X} (bank {bank})")
        pc = max(lo, h - args.context * 3)
        while pc <= h + 3:
            length, text = disasm.instr(data, pc)
            mark = " <== CALL" if pc == h else ""
            print(f"   {pc:06X}  {data[pc:pc + length].hex(' '):<9} {text}{mark}")
            pc += max(1, length)


if __name__ == "__main__":
    main()
