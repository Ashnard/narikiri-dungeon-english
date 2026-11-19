"""Prototype a bank-91 dialogue redirect on a natural Martel-room checkpoint.

This writes only a research ROM under work/vwf; it is not a production hook.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]
import insert
import nd
import vwf_rom_harness as h
from progress_vwf_saved_pages import border_cells

BANK = 0x91
ENTRY = 0x09AC30
HELPER = 0x7D40
PAGES = ["A STATUE OF MARTEL.", "SHE IS THE SPIRIT OF", "THE WORLD TREE YGGDRASIL.",
         "DURING THE DHAOS WAR,", "SHE SAVED HIS SOUL", "AND HIS HOMEWORLD."]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", action="store_true", help="exercise a child-name insertion in the expanded bank")
    parser.add_argument("--base", type=Path, default=ROOT / "work/vwf/pre_expansion_baseline.gbc",
                        help="VWF build before the production expansion hook")
    args = parser.parse_args()
    base = args.base
    rom = bytearray(base.read_bytes())
    assert rom[0x14086:0x14089] == bytes.fromhex("CD 3D 16")
    assert not any(rom[BANK * 0x4000:(BANK + 1) * 0x4000])
    pages = PAGES[:]
    source_pages = pages[:]
    if args.name:
        source_pages[0] = "{04D9} SEES A STATUE."
        pages[0] = "DIOA SEES A STATUE."
    encoded = insert.encode("|".join(source_pages)) + b"\0"
    rom[BANK * 0x4000:BANK * 0x4000 + len(encoded)] = encoded
    marker = h.marker_check_routine(expanded_bank=BANK)
    at = h.FONT_BANK * 0x4000 + h.MARKER_CHECK_ADDR - 0x4000
    rom[at:at + len(marker)] = marker
    asm = h.Asm(HELPER)
    asm.emit(0xFA, 0x06, 0xC7, 0xFE, ENTRY // 0x4000)
    asm.jr(0x20, "original")
    asm.emit(0xFA, 0x08, 0xC7, 0xFE, ((ENTRY % 0x4000 + 0x4000) >> 8))
    asm.jr(0x20, "original")
    asm.emit(0xFA, 0x07, 0xC7, 0xFE, ENTRY & 0xFF)
    asm.jr(0x20, "original")
    asm.emit(0x3E, BANK, 0xEA, 0x06, 0xC7,
             0xAF, 0xEA, 0x07, 0xC7, 0x3E, 0x40, 0xEA, 0x08, 0xC7)
    asm.label("original")
    asm.emit(0xCD, 0x3D, 0x16, 0xC9)
    helper = asm.resolve()
    cave = 5 * 0x4000 + HELPER - 0x4000
    assert cave >= 5 * 0x4000 + h.DISPATCH_ADDR - 0x4000 + len(h.full_dispatch_routine())
    assert cave + len(helper) <= 0x17E00 and not any(rom[cave:cave + len(helper)])
    rom[cave:cave + len(helper)] = helper
    rom[0x14086:0x14089] = bytes((0xCD, HELPER & 0xFF, HELPER >> 8))
    h.checksum(rom)
    out = ROOT / "work" / "vwf"
    suffix = "_name" if args.name else ""
    experimental = out / f"expanded_dialogue_probe{suffix}.gbc"
    experimental.write_bytes(rom)
    pb = nd.new_emulator(experimental)
    events = []
    try:
        with (out / "cold_story_english" / "rooms.state").open("rb") as f:
            pb.load_state(f)
        for index in range(12):
            for _ in range(3600):
                if pb.memory[0xFFD4] == 8:
                    break
                pb.tick(1, False)
            else:
                break
            pb.tick(30, True)
            pb.memory[0xFF4F] = 0
            tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
            bank = pb.memory[0xC706]
            entry = {"index": index, "bank": bank,
                     "pointer": f"{pb.memory[0xC708]:02X}{pb.memory[0xC707]:02X}",
                     "border": border_cells(pb, False), "frame_f0": bytes(pb.memory[0x8F00:0x8F10]).hex(),
                     "tiles_sha1": hashlib.sha1(tiles).hexdigest()}
            if index >= 1:
                # Page zero is an upper-screen room label; the expanded
                # description and following prompt use the lower frame.
                baseline = events[1] if index > 1 else entry
                entry["border_ok"] = all(v == baseline["border"][i] for i, v in enumerate(entry["border"])
                                         if i != 38)
                entry["frame_f0_ok"] = entry["frame_f0"] == baseline["frame_f0"]
            if 1 <= index <= len(pages):
                entry["expected"] = pages[index - 1]
                entry["golden_match"] = tiles == b"".join(h.golden_tiles(pages[index - 1])[:31])
            pb.screen.image.save(out / f"expanded_dialogue{suffix}_{index:02}.png")
            events.append(entry)
            pb.button_press("a")
            pb.tick(6, False)
            pb.button_release("a")
            for _ in range(1800):
                pb.tick(1, False)
                if pb.memory[0xFFD4] != 8:
                    break
        report = {"rom": str(experimental), "rom_sha1": hashlib.sha1(rom).hexdigest(),
                  "payload_bytes": len(encoded), "events": events}
        (out / f"expanded_dialogue_probe{suffix}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({"payload_bytes": len(encoded), "pages": len(events),
                          "golden": [e.get("golden_match") for e in events],
                          "banks": [e["bank"] for e in events]}, indent=2))
        return int(len(events) < len(pages) + 2 or events[-1]["bank"] != ENTRY // 0x4000 or
                   not all(e.get("golden_match") and e["border_ok"] and e["frame_f0_ok"]
                           for e in events[1:len(pages) + 1]))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
