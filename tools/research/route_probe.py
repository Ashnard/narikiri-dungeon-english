"""route_probe.py: walk a scripted route from a savestate and screenshot every leg.

The reported bug is specific: from the starting house, moving to the LEFT room loads a battle in the English build but not
in the Japan dump. Walking straight left stops at bookshelves, so the door needs a different approach path; this lets a
route like "down:3,left:12" be tried quickly, and saves a PNG per leg so the transition (or the battle) is visible.

    python -X utf8 tools/research/route_probe.py --rom build --route down:3,left:12 --hold 60
    python -X utf8 tools/research/route_probe.py --rom jp    --route down:3,left:12 --hold 60
"""
import argparse
import hashlib
import sys
from pathlib import Path

import nd
sys.path.insert(0, str(nd.ROOT / "tools"))
import vwf_rom_harness as vwf  # noqa: E402

STATES = nd.ROOT / "work" / "states"
OUT = nd.ROOT / "work" / "rooms"


def parse_route(spec):
    legs = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            button, count = part.split(":", 1)
            legs.append((button, int(count)))
        else:
            legs.append((part, 1))
    return legs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="build", choices=["build", "jp"])
    ap.add_argument("--rom-file", type=Path,
                    help="use an explicit ROM image (overrides --rom)")
    ap.add_argument("--state", default="en")
    ap.add_argument("--state-path", type=Path,
                    help="load this PyBoy state instead of work/states/gameplay_<state>.state")
    ap.add_argument("--route", default="left:10")
    ap.add_argument("--hold", type=int, default=60)
    ap.add_argument("--tail", type=int, default=0,
                    help="extra frames after the route, then capture once more")
    ap.add_argument("--zero-vwf-wram", action="store_true",
                    help="clear the VWF scratch WRAM bank after loading a stock-ROM state")
    ap.add_argument("--tag", default="")
    ap.add_argument("--save-state", type=Path,
                    help="save the final PyBoy state here for continued route exploration")
    args = ap.parse_args()

    rom = args.rom_file.resolve() if args.rom_file else (
        nd.ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
        if args.rom == "jp" else nd.ROOT / "build" / "topnd_en.gbc")
    pb = nd.new_emulator(rom)
    state_path = args.state_path.resolve() if args.state_path else (
        STATES / f"gameplay_{args.state}.state")
    with open(state_path, "rb") as fh:
        pb.load_state(fh)
    if args.zero_vwf_wram:
        old_svbk = pb.memory[0xFF70] & 7
        pb.memory[0xFF70] = vwf.VWF_WRAM_BANK
        pb.memory[0xD000:0xE000] = bytes(0x1000)
        pb.memory[0xFF70] = old_svbk or 1

    glyph_events = []

    def glyph_hook(_context):
        bank = int(pb.memory[0xC706])
        ptr = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
        old_svbk = pb.memory[0xFF70] & 7
        pb.memory[0xFF70] = vwf.VWF_WRAM_BANK
        active = int(pb.memory[vwf.PAGE_ACTIVE])
        checked = int(pb.memory[vwf.PAGE_CHECKED])
        pb.memory[0xFF70] = old_svbk or 1
        glyph_events.append({"bank": bank, "ptr": ptr, "code": int(pb.register_file.B),
                             "active": active, "checked": checked})

    pb.hook_register(5, 0x40BB, glyph_hook, None)

    OUT.mkdir(parents=True, exist_ok=True)
    tag = args.tag or f"{args.rom}_{args.state}"
    step = 0

    def shot(label):
        nonlocal step
        img = pb.screen.image
        name = f"{tag}_{step:02d}_{label}.png"
        img.save(OUT / name)
        ptr = pb.memory[0xC707] | pb.memory[0xC708] << 8
        recent = glyph_events[:]
        glyph_events.clear()
        rendered = "".join(chr(e["code"]) if 0x20 <= e["code"] <= 0x7E else "·"
                           for e in recent)
        old_svbk = pb.memory[0xFF70] & 7
        pb.memory[0xFF70] = vwf.VWF_WRAM_BANK
        page_flags = tuple(int(pb.memory[address]) for address in
                           (vwf.PAGE_ACTIVE, vwf.PAGE_CHECKED, vwf.PAGE_DRAWN))
        pb.memory[0xFF70] = old_svbk or 1
        lcdc = int(pb.memory[0xFF40])
        map_base = 0x9C00 if lcdc & 0x08 else 0x9800
        map_rows = []
        for screen_row in (14, 16):
            map_row = ((int(pb.memory[0xFF42]) // 8) + screen_row) & 31
            col0 = int(pb.memory[0xFF43]) // 8
            map_rows.append("".join(f"{pb.memory[0, map_base + map_row * 32 + ((col0 + c) & 31)]:02X}"
                                    for c in range(20)))
        print(f"{step:02d} {label:<12} {hashlib.sha1(img.tobytes()).hexdigest()[:10]} {name} "
              f"state={pb.memory[0xFFD4]} source={pb.memory[0xC706]:02X}:{ptr:04X} "
              f"scroll={pb.memory[0xFF43]},{pb.memory[0xFF42]} "
              f"flags={page_flags} glyphs={len(recent)} vwf={sum(e['active'] == 0x5A for e in recent)} "
              f"text={rendered!r} map={map_rows}")
        step += 1

    shot("start")
    for button, count in parse_route(args.route):
        for i in range(count):
            pb.button_press(button.upper())
            for _ in range(args.hold):
                pb.tick(1, True)
            pb.button_release(button.upper())
            nd.settle(pb)
            shot(f"{button}{i}")
    if args.tail:
        pb.tick(args.tail, True)
        shot(f"tail{args.tail}")
    if args.save_state:
        args.save_state.parent.mkdir(parents=True, exist_ok=True)
        with args.save_state.open("wb") as state_file:
            pb.save_state(state_file)
    pb.stop(save=False)


if __name__ == "__main__":
    main()
