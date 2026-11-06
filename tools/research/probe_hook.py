"""probe_hook.py: capture the character codes as the text engine draws them.

PyBoy cannot watch memory writes, but it can hook CPU execution. The map-cell writer was located during the renderer work
at bank 1, 0x4D1F (A = tile, DE = destination cell), so hooking it gives exactly the bytes the engine emits - the codes
of the message on screen. Those codes identify the ROM string, which plain byte searching has failed to find.

    python -X utf8 tools/research/probe_hook.py --hook 0x4D1F --bank 1
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402
import charmap_solved as pc  # noqa: E402


def walk(pb, button, frames=18):
    pb.button_press(button.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(6):
        pb.tick(1, True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(ROOT / "build" / "topnd_en.gbc"))
    ap.add_argument("--state", default=str(ROOT / "work" / "repro" / "after_intro.state"))
    ap.add_argument("--bank", type=lambda s: int(s, 0), default=1)
    ap.add_argument("--hook", type=lambda s: int(s, 0), default=0x4D1F)
    args = ap.parse_args()

    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    log = []

    def on_write(ctx):
        pyboy = ctx
        de = (pyboy.register_file.D << 8) | pyboy.register_file.E
        log.append((de, pyboy.register_file.A))

    pb.hook_register(args.bank, args.hook, on_write, pb)

    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    before = len(log)
    nd.press(pb, "a")
    for _ in range(40):
        pb.tick(1, True)
    after = len(log)
    print(f"hook fired {after - before} times during the A press ({after} total)")

    if after > before:
        codes = bytes(a for _hl, a in log[before:after])
        print(f"codes: {codes.hex()}")
        print(f"decoded: {pc.decode(codes, 0)!r}")
        # tiles carry the code plus 0x9F
        shifted = bytes((a - 0x9F) & 0xFF for a in codes)
        print(f"minus 0x9F: {shifted.hex()}")
        print(f"decoded  : {pc.decode(shifted, 0)!r}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
