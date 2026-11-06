"""probe_pointer.py: read the text engine's stream pointer while a line is on screen.

Static searching has failed twice for these lines (no literal "DIO" in the ROM, and "のへや" appears only in unrelated
strings), which suggests the text is either assembled or stored with codes the reverse map gets wrong. The engine keeps
its stream pointer in WRAM (0xC748, from the earlier renderer work), so reading it while the line is displayed gives the
actual ROM address, and the bank can be found by checking which bank's bytes decode to the text on screen.

    python -X utf8 tools/research/probe_pointer.py --down 4 --left 10 --a-presses 6
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402
import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
PTR = 0xC748
COL = 0xC705
SLOT = 0xC700


def walk(pb, button, frames=18):
    pb.button_press(button.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(6):
        pb.tick(1, True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=str(ROOT / "work" / "repro" / "after_intro.state"))
    ap.add_argument("--down", type=int, default=4)
    ap.add_argument("--left", type=int, default=10)
    ap.add_argument("--a-presses", type=int, default=6)
    args = ap.parse_args()

    data = ROM.read_bytes()
    pb = nd.new_emulator()
    with open(args.state, "rb") as fh:
        pb.load_state(fh)
    for _ in range(args.down):
        walk(pb, "down")
    for _ in range(args.left):
        walk(pb, "left")

    for i in range(args.a_presses):
        nd.press(pb, "a")
        for _ in range(24):
            pb.tick(1, True)
        lo = pb.memory[0, PTR]
        hi = pb.memory[0, PTR + 1]
        pointer = lo | (hi << 8)
        slot = pb.memory[0, SLOT]
        col = pb.memory[0, COL]
        print(f"A{i:02d}: ptr={pointer:#06X} slot={slot:#04X} col={col}")
        if not (0x4000 <= pointer < 0x8000):
            continue
        # try every bank: the 16-bit pointer is a CPU address in the 0x4000 window
        for bank in range(len(data) // 0x4000):
            off = bank * 0x4000 + (pointer - 0x4000)
            if off + 48 > len(data):
                continue
            chunk = data[off:off + 48]
            end = chunk.find(b"\x00")
            text = pc.decode(chunk[:end] if end >= 0 else chunk, 0)
            if any("\u3040" <= ch <= "\u30ff" for ch in text[:8]):
                print(f"     bank {bank:2d} @ {off:#08X}: {text[:40]!r}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
