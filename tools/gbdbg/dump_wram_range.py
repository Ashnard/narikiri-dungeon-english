#!/usr/bin/env python3
"""dump_wram_range.py: print a WRAM range from one or two savestates side by side.

WRAM lives at state offset 0x4400 (verified with offsetof). Bank 0 is CPU 0xC000-0xCFFF, so a CPU address maps to
0x4400 + (addr - 0xC000) for bank 0, and to 0x4400 + 0x1000 * bank + (addr - 0xD000) for banks 1-7.

    python3 dump_wram_range.py 0xC600 0xC780 STATE_A [STATE_B]
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WRAM_OFF = 0x4400


def load(path):
    out = Path('/tmp/_r.bin')
    subprocess.run([sys.executable, str(HERE / 'extract_state.py'), path, str(out)],
                   check=True, stdout=subprocess.DEVNULL)
    return out.read_bytes()


def offset_for(addr):
    if 0xC000 <= addr <= 0xCFFF:
        return WRAM_OFF + (addr - 0xC000)
    return WRAM_OFF + 0x1000 * ((addr >> 12) & 7) + (addr & 0x0FFF)


def main():
    lo = int(sys.argv[1], 0)
    hi = int(sys.argv[2], 0)
    labels = [Path(p).name for p in sys.argv[3:]]
    data = [load(p) for p in sys.argv[3:]]

    print(f"{'ADDR':>6}  " + "  ".join(f"{lab:>42}" for lab in labels))
    for addr in range(lo, hi, 16):
        off = offset_for(addr)
        row = [d[off:off + 16] for d in data]
        cells = "  ".join(f"{r.hex():32}" for r in row)
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in row[0])
        print(f"{addr:#06X}  {cells}  |{ascii_part}|")


if __name__ == '__main__':
    main()
