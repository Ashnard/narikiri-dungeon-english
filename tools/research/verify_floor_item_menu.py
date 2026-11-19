"""Exercise the real bank-13 menu upload call site with every item selector."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research"), str(ROOT / "script")]
import nd
import vwf_rom_harness as harness
from dungeon_items import ITEMS


def main():
    source = ROOT / "build" / "topnd_en_vwf.gbc"
    out = ROOT / "work" / "vwf"
    rom = bytearray(source.read_bytes())
    # Stop after the native tile-map list is populated; VBlank keeps running.
    if any(rom[0x37FF0:0x37FFB]):
        raise RuntimeError("fixture idle loop space occupied")
    rom[0x37FF0:0x37FFB] = bytes.fromhex("cd 48 09 cd f7 04 e7 46 01 18 fe")
    rom[0x36ABA:0x36ABD] = bytes.fromhex("c3 f0 7f")
    harness.checksum(rom)
    fixture = out / "floor_menu_fixture.gbc"
    fixture.write_bytes(rom)
    rows = []
    for selector in range(64):
        pb = nd.new_emulator(fixture)
        arrived = []
        entry = []
        pb.hook_register(0x90, 0x4010, lambda _: entry.append(pb.register_file.C), None)
        def done(_):
            arrived.append(bytes(pb.memory[0xC200:0xC20A]).hex())
        pb.hook_register(13, 0x6ABA, done, None)
        try:
            with (out / "control_prefix_entry.state").open("rb") as state:
                pb.load_state(state)
            pb.memory[0x2100] = 13
            pb.register_file.PC = 0x6A9E
            pb.register_file.C = selector
            pb.memory[0x9200:0x9300] = bytes([0x55]) * 256
            pb.memory[0x91F0:0x9200] = bytes([0xA5]) * 16
            pb.memory[0x9300:0x9310] = bytes([0x5A]) * 16
            for _ in range(12):
                pb.tick(1, False)
            actual = bytes(pb.memory[0x9200:0x9300])
            expected = b"".join(harness.golden_tiles(ITEMS[selector][1])[:16]) if selector < 58 else bytes(256)
            rows.append({"selector": selector, "returned": bool(arrived),
                         "final_pc": f"{pb.register_file.PC:04X}",
                         "bank_id": pb.memory[0x4000],
                         "queued": arrived[:1],
                         "entry_c": entry[:1],
                         "tiles_match": actual == expected,
                         "preceding_tile_unchanged": bytes(pb.memory[0x91F0:0x9200]) == bytes([0xA5]) * 16,
                         "following_tile_unchanged": bytes(pb.memory[0x9300:0x9310]) == bytes([0x5A]) * 16,
                         "tile_list_matches": bytes(pb.memory[0xD445:0xD455]) == bytes(range(0x20, 0x30)),
                         "actual_sha1": hashlib.sha1(actual).hexdigest(),
                         "expected_sha1": hashlib.sha1(expected).hexdigest()})
        finally:
            pb.stop(save=False)
    report = {"rom_sha1": hashlib.sha1(source.read_bytes()).hexdigest(), "selectors": rows}
    (out / "floor_menu_runtime.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    failed = [row for row in rows if not all(row[key] for key in (
        "returned", "tiles_match", "preceding_tile_unchanged", "following_tile_unchanged", "tile_list_matches"))]
    print(json.dumps({"tested": len(rows), "failed_count": len(failed), "first_failure": failed[:1]}, indent=2))
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
