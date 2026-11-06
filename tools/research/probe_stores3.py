"""probe_stores3.py: hook store opcodes across many banks, count every fire, and report map writes.

probe_stores2 hooked 1550 sites in banks 0-3 and captured no writes into the tile map. Before assuming the box is drawn
by a different instruction, this checks that any hooked site fires at all, and widens the bank range.

    python -X utf8 tools/research/probe_stores3.py --banks 0 1 2 3 4 5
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
    ap.add_argument("--banks", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--max", type=int, default=20)
    args = ap.parse_args()

    data = ROM.read_bytes()
    sites = []
    for bank in args.banks:
        base = bank * 0x4000
        for off in range(0x4000):
            if data[base + off] in OPS:
                sites.append((bank, off, data[base + off]))
    print(f"hooking {len(sites)} store sites in banks {args.banks}")

    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    fired = {}
    mapwrites = []

    def make_cb(bank, addr, reg):
        key = (bank, addr)
        def cb(ctx):
            fired[key] = fired.get(key, 0) + 1
            p = ctx
            r = p.register_file
            if reg == "DE":
                dest = (r.D << 8) | r.E
            elif reg == "BC":
                dest = (r.B << 8) | r.C
            else:
                dest = r.HL
            if 0x9800 <= dest <= 0x9FFF:
                mapwrites.append((bank, addr, dest, r.A))
        return cb

    for bank, addr, op in sites:
        pb.hook_register(bank, (0x4000 + addr) if bank else addr, make_cb(bank, addr, OPS[op]), pb)

    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    n_fired = len(fired)
    n_map = len(mapwrites)
    nd.press(pb, "a")
    for _ in range(60):
        pb.tick(1, True)

    print(f"distinct hooked sites executed: {len(fired)} (before the A press: {n_fired})")
    print(f"map writes: {len(mapwrites) - n_map}")
    top = sorted(fired.items(), key=lambda kv: -kv[1])[:args.max]
    for (bank, addr), count in top:
        print(f"  hot site bank {bank} {addr:#06X}: {count}")

    grouped = {}
    for bank, addr, dest, a in mapwrites[n_map:]:
        grouped.setdefault((bank, addr), []).append((dest, a))
    for (bank, addr), items in list(grouped.items())[:args.max]:
        tiles = bytes(a for _d, a in items)
        print(f"  MAP bank {bank} {addr:#06X}: {len(items)} writes")
        print(f"    tiles     : {tiles.hex()}")
        print(f"    minus 0x9F: {pc.decode(bytes((x - 0x9F) & 0xFF for x in tiles), 0)!r}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
