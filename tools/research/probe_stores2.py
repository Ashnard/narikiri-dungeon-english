"""probe_stores2.py: hook every VRAM-store opcode in several banks and log writes into the tile map.

The first attempt hooked only `ld [de],a` (0x12) in banks 0-1 and captured nothing, so the box must be drawn through a
different store form. This hooks the other one-byte stores:
    0x77 ld [hl],a     0x22 ld [hl+],a     0x32 ld [hl-],a     0x02 ld [bc],a
and records only writes whose destination is inside the two tile maps (0x9800-0x9FFF).

    python -X utf8 tools/research/probe_stores2.py --banks 0 1 2 3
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

# opcode -> which register pair holds the destination
OPS = {0x12: "DE", 0x77: "HL", 0x22: "HL", 0x32: "HL", 0x02: "BC"}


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
    ap.add_argument("--banks", type=int, nargs="+", default=[0, 1, 2, 3])
    ap.add_argument("--max", type=int, default=30)
    args = ap.parse_args()

    data = ROM.read_bytes()
    sites = []
    for bank in args.banks:
        base = bank * 0x4000
        for off in range(0x4000):
            op = data[base + off]
            if op in OPS:
                sites.append((bank, off, op))
    print(f"hooking {len(sites)} store sites in banks {args.banks}")

    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    log = []

    def make_cb(bank, addr, reg):
        def cb(ctx):
            p = ctx
            r = p.register_file
            if reg == "DE":
                dest = (r.D << 8) | r.E
            elif reg == "BC":
                dest = (r.B << 8) | r.C
            else:
                dest = r.HL
            if 0x9800 <= dest <= 0x9FFF:
                log.append((bank, addr, dest, r.A))
        return cb

    for bank, addr, op in sites:
        pb.hook_register(bank, (0x4000 + addr) if bank else addr, make_cb(bank, addr, OPS[op]), pb)

    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    n0 = len(log)
    nd.press(pb, "a")
    for _ in range(60):
        pb.tick(1, True)
    print(f"map writes captured: {len(log) - n0}")

    grouped = {}
    for bank, addr, dest, a in log[n0:]:
        grouped.setdefault((bank, addr), []).append((dest, a))

    for (bank, addr), items in list(grouped.items())[:args.max]:
        tiles = bytes(a for _d, a in items)
        print(f"  bank {bank} {addr:#06X}: {len(items)} writes, dest {items[0][0]:04X}..{items[-1][0]:04X}")
        print(f"    tiles     : {tiles.hex()}")
        print(f"    minus 0x9F: {pc.decode(bytes((x - 0x9F) & 0xFF for x in tiles), 0)!r}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
