"""Regress the bottom dialogue box at SCY=128 in Olive village."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/research")]
sys.path.insert(0, str(ROOT / "script"))
import nd
import vwf_rom_harness as h
from vwf_expanded_text import ENTRIES
from progress_vwf_saved_pages import border_cells
from qa_routes import held, tap


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/olive_scroll_candidate.gbc")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    pb = nd.new_emulator(args.rom)
    before = {}
    try:
        def entry(_):
            ptr = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
            if pb.memory[0xC706] == 0x21 and ptr == 0x4145 and not before:
                pb.memory[0xFF4F] = 0
                before["map"] = bytes(pb.memory[0x9800:0x9C00])
                before["f0"] = bytes(pb.memory[0x8F00:0x8F10])
                before["border"] = border_cells(pb, False)
        pb.hook_register(5, 0x4086, entry, None)
        with (out / "olive_find_witch_b.state").open("rb") as f:
            pb.load_state(f)
        held(pb, "left", 32, 20)
        tap(pb, "up", 25)
        tap(pb, "a", 120)
        if not before:
            raise RuntimeError("Olive witch-tower villager was not reached")
        pb.memory[0xFF4F] = 0
        current = bytes(pb.memory[0x9800:0x9C00])
        origin_y, origin_x = int(pb.memory[0xC741]), int(pb.memory[0xC742])
        def cell(row, col):
            return current[((row & 31) * 32) + (col & 31)]
        top = bytes(cell(origin_y + 1, origin_x + 2 + x) for x in range(16))
        bottom = bytes(cell(origin_y + 3, origin_x + 2 + x) for x in range(15))
        scy = int(pb.memory[0xFF42])
        # This scene keeps the upper five visible tile rows outside the box.
        offbox = all(current[((scy // 8 + y) % 32) * 32 + x] ==
                     before["map"][((scy // 8 + y) % 32) * 32 + x]
                     for y in range(5) for x in range(32))
        frame = border_cells(pb, False)
        # The animated continuation arrow can change its frame tile.
        frame_ok = all(v == before["border"][i] for i, v in enumerate(frame) if i != 38)
        tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
        report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(),
                  "scx": int(pb.memory[0xFF43]), "scy": scy, "origin": [origin_y, origin_x],
                  "state": int(pb.memory[0xFFD4]),
                  "top_map_ok": top == bytes(range(0xE0, 0xF0)),
                  "bottom_map_ok": bottom == bytes(range(0xF1, 0x100)),
                  "golden_ok": tiles == b"".join(h.golden_tiles(ENTRIES[0x084145].split("|")[0])[:31]),
                  "offbox_unchanged": offbox, "frame_ok": frame_ok,
                  "frame_f0_ok": bytes(pb.memory[0x8F00:0x8F10]) == before["f0"]}
        pb.screen.image.save(out / "olive_scroll_fixed.png")
        (out / "olive_scroll_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return int(not all(report[k] for k in ("top_map_ok", "bottom_map_ok", "golden_ok",
                                                "offbox_unchanged", "frame_ok", "frame_f0_ok")))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
