"""probe_stores.py: hook every `ld [de],a` site in banks 0-1 and log writes into the tile map.

PyBoy cannot watch memory, but it can hook execution, and `ld [de],a` is the one-byte opcode 0x12. So: find every 0x12 in
banks 0 and 1, hook those addresses, and record only the hits whose DE lands in the map range and whose A looks like a
character code. That catches the routine that draws the dialogue box without needing a working binjgb route.

    python -X utf8 tools/research/probe_stores.py --banks 0 1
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
    ap.add_argument("--banks", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--max", type=int, default=40)
    args = ap.parse_args()

    data = ROM.read_bytes()
    hits = []
    for bank in args.banks:
        base = bank * 0x4000
        for off in range(0x4000):
            if data[base + off] == 0x12:          # ld [de],a
                hits.append((bank, off))
    print(f"hooking {len(hits)} candidate store sites")

    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    log = []

    def make_cb(bank, addr):
        def cb(ctx):
            p = ctx
            de = (p.register_file.D << 8) | p.register_file.E
            if 0x9800 <= de <= 0x9FFF:
                log.append((bank, addr, de, p.register_file.A))
        return cb

    for bank, addr in hits:
        pb.hook_register(bank, 0x4000 + addr if bank else addr, make_cb(bank, addr), pb)

    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    n0 = len(log)
    nd.press(pb, "a")
    for _ in range(60):
        pb.tick(1, True)
    print(f"map writes captured during the A press: {len(log) - n0}")

    seen = {}
    for bank, addr, de, a in log[n0:]:
        key = (bank, addr)
        seen.setdefault(key, []).append((de, a))

    for (bank, addr), items in list(seen.items())[:args.max]:
        codes = bytes(a for _de, a in items)
        print(f"  bank {bank} {addr:#06X}: {len(items)} writes, DE {items[0][0]:04X}..{items[-1][0]:04X}")
        print(f"    tiles {codes.hex()}")
        print(f"    minus 0x9F: {pc.decode(bytes((x - 0x9F) & 0xFF for x in codes), 0)!r}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
