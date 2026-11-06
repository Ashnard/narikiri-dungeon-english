#!/usr/bin/env python3
"""diff_wram.py: compare the WRAM of two mGBA savestates.

Layout (verified with offsetof, not counted by hand):
    VRAM at 0x400 (16 KB), WRAM at 0x4400 (32 KB), OAM at 608, IO/H RAM 768/896.

WRAM bank 0 is mapped at 0xC000, so state offset 0x4400 corresponds to CPU 0xC000. That is where the game keeps its
player coordinates and current map, so a before/after pair of a bad room transition localises the wrong destination.

    python3 diff_wram.py BEFORE.ss1 AFTER.ss2
"""
import sys
from pathlib import Path

WRAM_OFF = 0x4400
WRAM_SIZE = 0x8000
CPU_BASE = 0xC000
sys.path.insert(0, str(Path(__file__).resolve().parent))
import subprocess


def load(path):
    out = Path('/tmp/_w.bin')
    subprocess.run([sys.executable, str(Path(__file__).with_name('extract_state.py')), path, str(out)],
                   check=True, stdout=subprocess.DEVNULL)
    return out.read_bytes()


def main():
    a = load(sys.argv[1])
    b = load(sys.argv[2])
    wa = a[WRAM_OFF:WRAM_OFF + WRAM_SIZE]
    wb = b[WRAM_OFF:WRAM_OFF + WRAM_SIZE]

    runs = []
    for i in range(WRAM_SIZE):
        if wa[i] != wb[i]:
            if runs and i == runs[-1][1]:
                runs[-1][1] = i + 1
            else:
                runs.append([i, i + 1])

    print(f"{len(runs)} WRAM ranges differ ({sum(hi - lo for lo, hi in runs)} bytes)")
    interesting = []
    for lo, hi in runs:
        n = hi - lo
        # small values that became large ones are candidates for a bad coordinate or a bad map id
        small_a = all(x <= 0x1F for x in wa[lo:hi])
        small_b = all(x <= 0x1F for x in wb[lo:hi])
        tag = "  <-- small values both sides" if (small_a and small_b) else ""
        print(f"  bank{(lo // 0x1000)}: CPU {CPU_BASE + (lo % 0x1000):#06X} ({n:3d}) "
              f"A={wa[lo:min(hi, lo + 16)].hex()} B={wb[lo:min(hi, lo + 16)].hex()}{tag}")
        if n <= 8 and small_a != small_b:
            interesting.append((CPU_BASE + (lo % 0x1000), list(wa[lo:hi]), list(wb[lo:hi])))

    if interesting:
        print("\ncoordinate-shaped changes (in range -> out of range):")
        for addr, va, vb in interesting:
            print(f"  {addr:#06X}: {va} -> {vb}")

    # A tile coordinate on this screen is 0..20 (40x36 tiles is the largest map, but the visible box is 20x18). A byte
    # that was a valid coordinate and is now larger than that is the strongest candidate for "player outside bounds".
    print("\nbytes that went from a plausible tile coordinate (<=0x14) to larger, or the reverse:")
    for lo, hi in runs:
        if hi - lo > 4:
            continue
        for i in range(lo, hi):
            x, y = wa[i], wb[i]
            if (x <= 0x14 < y) or (y <= 0x14 < x):
                print(f"  CPU {CPU_BASE + (i % 0x1000):#06X} bank{i // 0x1000}: {x:#04X} -> {y:#04X}")


if __name__ == "__main__":
    main()
