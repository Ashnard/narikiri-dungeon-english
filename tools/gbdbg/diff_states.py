#!/usr/bin/env python3
"""diff_states.py: what changed between two mGBA savestates?

The reported bug is that after a room transition the player is placed outside the walkable bounds, and sometimes in a
random room. Comparing the "before" and "after" states localises the destination: the bytes that changed hold the new
map id and the new coordinates, and a coordinate that is out of range is the bug itself.

    python ts  # placeholder
"""
import sys
from pathlib import Path


def extract(path):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import subprocess
    out = Path('/tmp/_diff.bin')
    subprocess.run([sys.executable, str(Path(__file__).with_name('extract_state.py')), path, str(out)], check=True)
    return out.read_bytes()


def main():
    a = extract(sys.argv[1])
    b = extract(sys.argv[2])
    if len(a) != len(b):
        raise SystemExit(f"different sizes: {len(a)} vs {len(b)}")

    runs = []
    for i in range(len(a)):
        if a[i] != b[i]:
            if runs and i == runs[-1][1]:
                runs[-1][1] = i + 1
            else:
                runs.append([i, i + 1])

    print(f"{len(a)} bytes compared, {sum(hi - lo for lo, hi in runs)} differ in {len(runs)} ranges")
    for lo, hi in runs:
        n = hi - lo
        tail = "" if n <= 32 else f" ...{n} bytes"
        print(f"  {lo:#07X}-{hi:#07X} ({n:5d}) A={a[lo:min(hi, lo + 24)].hex()}")
        print(f"                        B={b[lo:min(hi, lo + 24)].hex()}{tail}")


if __name__ == "__main__":
    main()
