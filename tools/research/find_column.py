"""find_column.py: find the text engine's column counter in WRAM.

The prologue types out at boot, so WRAM can be sampled while the counter is running. The wrap happens at 16 characters
because something counts to 16 - if that counter is a plain RAM byte, watching it climb during typing locates both the
counter and, from there, the code that compares it.

The test string is "ABCDEFGHIJKLMNOPQR" (see the wrap experiment in docs/status.md), which draws A..P on line 1 and
Q,R on line 2, so a counter should go 0..15 and reset.

    python -X utf8 tools/research/find_column.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

ROM = nd.ROOT / "build" / "topnd_en.gbc"
OUT = nd.ROOT / "work" / "column"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(ROM)
    nd.boot(pb, frames=600)   # reach the prologue, which types at boot

    frames = []
    for _ in range(240):
        pb.tick(1, True)
        frames.append(bytes(pb.memory[0xC000:0xE000]))

    length = len(frames[0])
    interesting = []
    for off in range(length):
        values = [f[off] for f in frames]
        lo, hi = min(values), max(values)
        # a column counter stays in a small range and sweeps upward as characters are drawn
        if 12 <= hi <= 19 and lo <= 1:
            distinct = len(set(values))
            if distinct >= 8:
                interesting.append((off, lo, hi, distinct, values[:40]))

    print(f"{len(interesting)} WRAM byte(s) behave like a column counter")
    for off, lo, hi, distinct, sample in interesting[:12]:
        print(f"   C{off + 0xC000:04X} range {lo}..{hi} distinct {distinct}")
        print(f"        {sample}")
    pb.screen.image.save(OUT / "screen.png")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
