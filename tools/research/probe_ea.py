"""probe_ea.py: hook absolute stores (`ld [nn],a`, opcode 0xEA) and log tile-map writes.

Round 2 established that the dialogue box is not drawn by any of the indexed store opcodes in banks 0-3, and that nothing
is staged in WRAM. The remaining in-band candidate is the absolute store 0xEA: `ld [nn],a`, whose destination is the
two-byte little-endian immediate that follows the opcode.

    python -X utf8 tools/research/probe_ea.py --banks 0 1 2 3 4 5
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
    ap.add_argument("--max", type=int, default=20)
    args = ap.parse_args()

    data = ROM.read_bytes()
    sites = []
    for bank in args.banks:
        base = bank * 0x4000
        for off in range(0x4000 - 2):
            if data[base + off] == 0xEA:
                dest = data[base + off + 1] | (data[base + off + 2] << 8)
                sites.append((bank, off, dest))
    print(f"hooking {len(sites)} absolute-store sites in banks {args.banks}")

    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    fired = {}
    mapwrites = []

    def make_cb(bank, addr, static_dest):
        def cb(ctx):
            key = (bank, addr)
            fired[key] = fired.get(key, 0) + 1
            a = ctx.register_file.A
            if 0x9800 <= static_dest <= 0x9FFF:
                mapwrites.append((bank, addr, static_dest, a))
        return cb

    for bank, addr, dest in sites:
        pb.hook_register(bank, (0x4000 + addr) if bank else addr, make_cb(bank, addr, dest), pb)

    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    nd.press(pb, "a")
    for _ in range(60):
        pb.tick(1, True)

    print(f"distinct sites executed: {len(fired)}")
    print(f"tile-map writes: {len(mapwrites)}")
    grouped = {}
    for bank, addr, dest, a in mapwrites:
        grouped.setdefault((bank, addr, dest), []).append(a)
    for (bank, addr, dest), values in list(grouped.items())[:args.max]:
        tiles = bytes(values)
        print(f"  MAP bank {bank} {addr:#06X} -> {dest:#06X}: {len(values)} writes")
        print(f"    tiles {tiles.hex()}")
        print(f"    text  {pc.decode(bytes((x - 0x9F) & 0xFF for x in tiles), 0)!r}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
