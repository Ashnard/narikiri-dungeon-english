#!/usr/bin/env python3
"""state_pc.py: read the CPU registers mGBA serialised, to see where the game is after the bug.

The GB savestate starts with header fields, then the CPU block at offset 32: a,f,b,c,d,e,h,l (8), sp (2), pc (2), so SP is
at +8 and PC at +10. IE lives in the IO block; IF is inside the io array.

    python3 state_pc.py STATE...
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CPU = 32
WRAM_OFF = 0x4400


def load(path):
    out = Path('/tmp/_pc.bin')
    subprocess.run([sys.executable, str(HERE / 'extract_state.py'), path, str(out)],
                   check=True, stdout=subprocess.DEVNULL)
    return out.read_bytes()


def main():
    for path in sys.argv[1:]:
        d = load(path)
        a, f, b, c, e_reg, d_reg, h, l = d[CPU:CPU + 8]
        sp = d[CPU + 8] | (d[CPU + 9] << 8)
        pc = d[CPU + 10] | (d[CPU + 11] << 8)
        print(f"{Path(path).name}: PC={pc:#06X} SP={sp:#06X} AF={a:02X}{f:02X} BC={b:02X}{c:02X} "
              f"DE={d_reg:02X}{e_reg:02X} HL={h:02X}{l:02X}")


if __name__ == '__main__':
    main()
