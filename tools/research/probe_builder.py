"""probe_builder.py: hook the text builder and log the registers that carry the source.

The map-cell store at 0x4D24 turned out to be a fill, not the text. The renderer work located the text builder at bank 5,
0x40C1 (and the loop at 0x4086, the wrap check at 0x40A2). Hooking the builder and logging HL/DE/BC/A should show the
ROM pointer the engine is reading from, which is the address we need.

    python -X utf8 tools/research/probe_builder.py --bank 5 --hook 0x40C1
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402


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
    ap.add_argument("--bank", type=lambda s: int(s, 0), default=5)
    ap.add_argument("--hook", type=lambda s: int(s, 0), default=0x40C1)
    ap.add_argument("--max", type=int, default=40)
    args = ap.parse_args()

    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    log = []

    def cb(ctx):
        p = ctx
        r = p.register_file
        log.append((r.PC, r.A, r.B, r.C, r.D, r.E, r.HL))

    pb.hook_register(args.bank, args.hook, cb, pb)

    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    n0 = len(log)
    nd.press(pb, "a")
    for _ in range(40):
        pb.tick(1, True)
    n1 = len(log)
    print(f"hook fired {n1 - n0} times during the A press ({n1} total)")
    for pc, a, b, c, d, e, hl in log[n0:n0 + args.max]:
        print(f"  PC={pc:04X} A={a:02X} BC={b:02X}{c:02X} DE={d:02X}{e:02X} HL={hl:04X}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
