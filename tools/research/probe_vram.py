"""probe_vram.py: log every store into video memory or OAM while a message is drawn.

So far the sweep has filtered on the tile MAP (0x9800-0x9FFF) and found nothing, across indexed stores, absolute stores and
three banks of code. That points at the box not being map-based at all: it may be drawn as sprites, in which case the
writes land in the sprite table (0xFE00-0xFE9F) and in tile DATA (0x8000-0x97FF) instead.

This logs every store whose destination is anywhere in 0x8000-0x9FFF or 0xFE00-0xFE9F, grouped by site, and reports the
first bytes written to each, so a character-code pattern stands out.

    python -X utf8 tools/research/probe_vram.py --banks 0 1 2 3
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"

# opcode -> register holding the destination
OPS = {0x12: "DE", 0x77: "HL", 0x22: "HL", 0x32: "HL", 0x02: "BC"}

VRAM_LO, VRAM_HI = 0x8000, 0x9FFF
OAM_LO, OAM_HI = 0xFE00, 0xFE9F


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
    ap.add_argument("--max", type=int, default=25)
    args = ap.parse_args()

    data = ROM.read_bytes()
    sites = []
    for bank in args.banks:
        base = bank * 0x4000
        for off in range(0x4000):
            if data[base + off] in OPS:
                sites.append((bank, off, data[base + off]))
        for off in range(0x4000 - 2):
            if data[base + off] == 0xEA:
                sites.append((bank, off, 0xEA))
    print(f"hooking {len(sites)} store sites in banks {args.banks}")

    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    log = []

    def make_cb(bank, addr, op):
        def cb(ctx):
            r = ctx.register_file
            if op == 0xEA:
                dest = ctx.memory[bank, 0x4000 + addr + 1] | (ctx.memory[bank, 0x4000 + addr + 2] << 8) \
                    if bank else ctx.memory[0, addr + 1] | (ctx.memory[0, addr + 2] << 8)
            elif op in (0x77, 0x22, 0x32):
                dest = r.HL
            elif op == 0x12:
                dest = (r.D << 8) | r.E
            else:
                dest = (r.B << 8) | r.C
            if VRAM_LO <= dest <= VRAM_HI or OAM_LO <= dest <= OAM_HI:
                log.append((bank, addr, dest, r.A))
        return cb

    for bank, addr, op in sites:
        pb.hook_register(bank, (0x4000 + addr) if bank else addr, make_cb(bank, addr, op), pb)

    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    n0 = len(log)
    nd.press(pb, "a")
    for _ in range(60):
        pb.tick(1, True)
    print(f"video/OAM writes during the A press: {len(log) - n0}")

    grouped = {}
    for bank, addr, dest, a in log[n0:]:
        grouped.setdefault((bank, addr), []).append((dest, a))
    for (bank, addr), items in sorted(grouped.items(), key=lambda kv: -len(kv[1]))[:args.max]:
        values = bytes(a for _d, a in items)
        addrs = [d for d, _a in items]
        print(f"  bank {bank} {addr:#06X}: {len(items)} writes  dest {min(addrs):#06X}..{max(addrs):#06X}")
        print(f"    bytes {values[:32].hex()}")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
