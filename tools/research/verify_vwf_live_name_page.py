"""Verify the camera-scrolled village name dialogue against golden VWF tiles.

Build the current VWF ROM and provide the saved 04C0 dispatch state in
``work/vwf/story_04c0_dispatch.state`` before running this check.
"""
from __future__ import annotations

import hashlib
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]

import nd  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
STATE = ROOT / "work" / "vwf" / "story_04c0_dispatch.state"
OUTPUT = ROOT / "work" / "vwf" / "story_04c0_vwf_current.png"
TEXT = "My Home has{01}four rooms."


def vram_bank(pb, bank: int, start: int, end: int) -> bytes:
    pb.memory[0xFF4F] = bank
    result = bytes(pb.memory[start:end])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scroll-x", type=int, default=96,
                        help="set SCX for the saved scene (try 97 to exercise a one-pixel phase)")
    args = parser.parse_args()
    if not ROM.is_file() or not STATE.is_file():
        raise FileNotFoundError("build the VWF ROM and provide story_04c0_dispatch.state")

    harness.full_dispatch_routine()
    harness.live_flush_routine()
    harness.live_glyph_routine(harness.WORD_MEASURE_ADDR, harness.PAGE_DRAWN)
    harness.marker_check_routine()
    pb = nd.new_emulator(ROM)
    try:
        with STATE.open("rb") as state_file:
            pb.load_state(state_file)
        # The saved scene has already copied the house label from the old ROM
        # into WRAM at C993. Refresh that one field from the rebuilt text slot
        # so this ROM-independent checkpoint exercises the current translation.
        current_rom = (ROOT / "build" / "topnd_en.gbc").read_bytes()
        house_label = current_rom[0xE653:0xE65B]
        if not house_label.endswith(b"\0") or len(house_label) != 8:
            raise RuntimeError(f"unexpected translated house-label field: {house_label!r}")
        pb.memory[0xC993:0xC99B] = house_label
        start = {
            "pc": pb.register_file.PC,
            "source_bank": pb.memory[0xC706],
            "source_pointer": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
            "control": pb.register_file.A,
        }
        if (start["pc"] != 0x408D or start["source_bank"] != 39 or
                start["source_pointer"] != 0x4307 or start["control"] != 4):
            raise RuntimeError(f"saved state is not at the live 04C0 dispatcher: {start}")
        if not 0 <= args.scroll_x <= 255:
            raise ValueError("SCX must fit in one byte")
        if (args.scroll_x >> 3) + 2 + 16 > 32:
            raise ValueError("SCX leaves too few map columns for the 16-tile dialogue row")
        pb.memory[0xFF43] = args.scroll_x

        # The saved scene writes SCX during its camera update. Reassert the
        # requested phase at the glyph and flush entry points so this fixture
        # can exercise sub-tile alignment without editing the scene's camera.
        if args.scroll_x != 96:
            def force_scroll(_context) -> None:
                pb.memory[0xFF43] = args.scroll_x

            glyph_entry = harness.DISPATCH_ADDR + harness.DISPATCH_LABELS["glyph_entry"]
            pb.hook_register(5, glyph_entry, force_scroll, None)
            pb.hook_register(harness.FONT_BANK, harness.FLUSH_ADDR, force_scroll, None)

        before_map = vram_bank(pb, 0, 0x9800, 0x9C00)
        before_attributes = vram_bank(pb, 1, 0x9800, 0x9C00)
        before_frame_tile = vram_bank(pb, 0, 0x8F00, 0x8F10)
        pb.memory[0xFF4F] = 0

        for _ in range(1200):
            pb.tick(1, True)
            if pb.memory[0xFFD4] == 8:
                break
        pb.tick(1, True)
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        pb.screen.image.save(OUTPUT)

        after_map = vram_bank(pb, 0, 0x9800, 0x9C00)
        after_attributes = vram_bank(pb, 1, 0x9800, 0x9C00)
        top_tiles = [vram_bank(pb, 0, 0x8E00 + i * 16, 0x8E10 + i * 16)
                     for i in range(16)]
        bottom_tiles = [vram_bank(pb, 0, 0x8F10 + i * 16, 0x8F20 + i * 16)
                        for i in range(15)]
        after_frame_tile = vram_bank(pb, 0, 0x8F00, 0x8F10)
        pb.memory[0xFF4F] = 0

        expected = harness.golden_tiles(TEXT, start_pixel=args.scroll_x & 7)[:31]
        actual = top_tiles + bottom_tiles
        mismatches = [i for i, (got, want) in enumerate(zip(actual, expected)) if got != want]
        first_column = (args.scroll_x >> 3) + 2
        allowed = set()
        for row, columns in ((14, range(first_column, first_column + 16)),
                             (16, range(first_column, first_column + 15))):
            allowed.update(row * 32 + column for column in columns)
        map_changes = [i for i, (old, new) in enumerate(zip(before_map, after_map))
                       if old != new and i not in allowed]
        text_map_ok = (
            after_map[14 * 32 + first_column:14 * 32 + first_column + 16] == bytes(range(0xE0, 0xF0)) and
            after_map[16 * 32 + first_column:16 * 32 + first_column + 15] == bytes(range(0xF1, 0x100))
        )
        report = {
            "rom_sha1": hashlib.sha1(ROM.read_bytes()).hexdigest(),
            "start": start,
            "end_state": pb.memory[0xFFD4],
            "source_pointer_after": f"{(pb.memory[0xC707] | (pb.memory[0xC708] << 8)):04X}",
            "scroll_x": pb.memory[0xFF43],
            "requested_scroll_x": args.scroll_x,
            "pixel_phase": args.scroll_x & 7,
            "synthetic_phase_override": args.scroll_x != 96,
            "expected_text": TEXT,
            "expected_sha1": hashlib.sha1(b"".join(expected)).hexdigest(),
            "actual_sha1": hashlib.sha1(b"".join(actual)).hexdigest(),
            "tile_mismatches": mismatches,
            "text_map_ok": text_map_ok,
            "map_changes_outside_text": map_changes,
            "attributes_unchanged": before_attributes == after_attributes,
            "shared_f0_unchanged": before_frame_tile == after_frame_tile,
            "image": str(OUTPUT),
        }
        out_json = ROOT / "work" / "vwf" / "story_04c0_vwf_current.json"
        out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return int(not (report["end_state"] == 8 and not mismatches and text_map_ok and
                        not map_changes and report["attributes_unchanged"] and
                        report["shared_f0_unchanged"]))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
