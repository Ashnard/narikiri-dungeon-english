"""Cold-boot the production renderer with a marked page starting in `{04D9}`.

The temporary ROM changes only the first translated prologue string and its source
eligibility bits. It exercises the real bank-5 control dispatcher, the real name
token handler, and the production VWF routines in an ordinary textbox layout.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402
import insert  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402
from progress_vwf_name import dialogue_text_present  # noqa: E402

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
OUT = ROOT / "work" / "vwf"
ANCHOR = 0x0A1B0B
TEST_TEXT = "{04D9} ASKED OF FRANCINE."
ENTRY_STATE = OUT / "control_prefix_entry.state"
ENTRY_META = OUT / "control_prefix_entry.json"


def make_test_rom() -> Path:
    rom = bytearray(ROM.read_bytes())
    end = rom.find(b"\x00", ANCHOR)
    if end < 0:
        raise RuntimeError("prologue source has no terminator")
    marker_map_start = harness.MARKER_BASE
    # Clear all marks belonging to the replaced source string before setting
    # the exact control/glyph offsets for this one-page fixture.
    for address in range(ANCHOR, end + 1):
        mark_at = marker_map_start + (address >> 3)
        rom[mark_at] &= ~(1 << (address & 7))
    # Stop on an explicit page control so the game holds the text for input
    # instead of chaining straight into the next scripted prompt.
    encoded = insert.encode(TEST_TEXT) + b"\x02\x00"
    rom[ANCHOR:ANCHOR + len(encoded)] = encoded
    for offset, code in enumerate(encoded[:-1]):
        if code == 0x04 and offset + 1 < len(encoded) and encoded[offset + 1] == 0xD9:
            address = ANCHOR + offset
        elif 0x20 <= code <= 0x7E or code == 0xA1:
            address = ANCHOR + offset
        else:
            continue
        rom[marker_map_start + (address >> 3)] |= 1 << (address & 7)
    harness.checksum(rom)
    path = OUT / "control_prefix_test.gbc"
    path.write_bytes(rom)
    return path


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    test_rom = make_test_rom()
    harness.full_dispatch_routine()
    harness.live_flush_routine()
    harness.live_glyph_routine(harness.WORD_MEASURE_ADDR, harness.PAGE_DRAWN)
    harness.marker_check_routine()
    pb = nd.new_emulator(test_rom)
    try:
        control_calls = []
        active_glyphs = []
        expected = list(insert.encode("B ASKED OF FRANCINE."))
        active_flush = False
        waiting_for_final_tile = False
        queue_build_count = 0
        page_capture = []
        map_capture = []
        tile_capture = []
        flag_events = []
        f0_before = []

        def flag_snapshot(label):
            flag_events.append({
                "label": label,
                "pc": pb.register_file.PC,
                "a": pb.register_file.A,
                "bc": (pb.register_file.B << 8) | pb.register_file.C,
                "de": (pb.register_file.D << 8) | pb.register_file.E,
                "hl": pb.register_file.HL,
                "source_bank": pb.memory[0xC706],
                "source": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
                "rom_bank": pb.memory[0x2100],
                "byte_at_hl": pb.memory[pb.register_file.HL],
                "active": pb.memory[harness.PAGE_ACTIVE],
                "checked": pb.memory[harness.PAGE_CHECKED],
                "drawn": pb.memory[harness.PAGE_DRAWN],
                "name_carry": pb.memory[harness.PAGE_NAME_CONTROL],
                "name_seen": pb.memory[harness.PAGE_NAME_SEEN],
                "saved_pen": pb.memory[harness.PAGE_NAME_PEN],
                "saved_line": pb.memory[harness.PAGE_NAME_LINE],
                "pen": pb.memory[harness.PEN],
                "line": pb.memory[harness.LINE],
            })

        def control_hook(_):
            if (pb.register_file.A == 0x04 and
                    pb.memory[0xC706] == ANCHOR // 0x4000 and
                    (pb.memory[0xC707] | (pb.memory[0xC708] << 8)) ==
                    0x4000 + ANCHOR % 0x4000):
                if not f0_before:
                    f0_before.append(bytes(pb.memory[0x8F00:0x8F10]))
                control_calls.append({
                    "source_bank": pb.memory[0xC706],
                    "source_pointer": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
                })
                entry_meta = json.loads(ENTRY_META.read_text(encoding="utf-8")) if ENTRY_META.exists() else {}
                test_sha1 = hashlib.sha1(test_rom.read_bytes()).hexdigest()
                if (not ENTRY_STATE.exists() or
                        entry_meta.get("test_rom_sha1") != test_sha1):
                    with ENTRY_STATE.open("wb") as state_file:
                        pb.save_state(state_file)
                    ENTRY_META.write_text(json.dumps({
                        "test_rom_sha1": test_sha1,
                    }), encoding="utf-8")

        def glyph_hook(_):
            if pb.memory[harness.PAGE_ACTIVE] == 0x5A:
                active_glyphs.append({
                    "code": int(pb.register_file.B),
                    "pen_in": pb.memory[harness.PEN],
                    "name_carry": pb.memory[harness.PAGE_NAME_CONTROL],
                    "name_seen": pb.memory[harness.PAGE_NAME_SEEN],
                    "saved_pen": pb.memory[harness.PAGE_NAME_PEN],
                    "line_in": pb.memory[harness.LINE],
                    "page_drawn": pb.memory[harness.PAGE_DRAWN],
                    "page_bitmap": pb.memory[harness.PAGE_BITMAP],
                    "stock_column": pb.memory[0xC704],
                    "stock_line": pb.memory[0xC705],
                    "source": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
                })

        def queue_built(_):
            nonlocal active_flush, queue_build_count
            active_flush = True
            queue_build_count += 1

        def executor(_):
            nonlocal waiting_for_final_tile
            hl = pb.register_file.HL
            source = pb.memory[hl + 2] | (pb.memory[hl + 3] << 8)
            if active_flush and source == 0xD5E0:
                waiting_for_final_tile = True

        def copy_done(_):
            nonlocal active_flush, waiting_for_final_tile
            if (waiting_for_final_tile and len(active_glyphs) >= len(expected) and
                    [g["code"] for g in active_glyphs[:len(expected)]] == expected):
                image = OUT / "control_prefix_test.png"
                pb.screen.image.save(image)
                page_capture.append(str(image))
                with (OUT / "control_prefix_upload.state").open("wb") as state_file:
                    pb.save_state(state_file)
                map_capture.append({
                    "row14": [pb.memory[0x9800 + 14 * 32 + col] for col in range(20)],
                    "row16": [pb.memory[0x9800 + 16 * 32 + col] for col in range(20)],
                    "line": pb.memory[harness.LINE],
                    "pen": pb.memory[harness.PEN],
                    "page_active": pb.memory[harness.PAGE_ACTIVE],
                })
                expected_tiles = harness.golden_tiles("B ASKED OF FRANCINE.")
                actual_top = [bytes(pb.memory[0x8E00 + i * 16:0x8E10 + i * 16]) for i in range(16)]
                actual_bottom = [bytes(pb.memory[0x8F10 + i * 16:0x8F20 + i * 16]) for i in range(15)]
                tile_capture.append({
                    "top_matches_golden": actual_top == expected_tiles[:16],
                    "bottom_matches_golden": actual_bottom == expected_tiles[16:31],
                    "frame_tile_f0_unchanged": bool(f0_before) and
                        bytes(pb.memory[0x8F00:0x8F10]) == f0_before[0],
                    "top_first_tile": actual_top[0].hex(),
                    "expected_first_tile": expected_tiles[0].hex(),
                })
                active_flush = False
                waiting_for_final_tile = False

        pb.hook_register(5, 0x408D, control_hook, None)
        pb.hook_register(5, 0x4092, lambda _: flag_snapshot("dispatch_after_control"), None)
        pb.hook_register(5, 0x40BB, glyph_hook, None)
        for label in ("wrap_entry", "wrap_marker_lookup", "wrap_marker_done",
                      "control_original", "control_name_original", "control_name_resume"):
            if label in harness.DISPATCH_LABELS:
                address = harness.DISPATCH_ADDR + harness.DISPATCH_LABELS[label]
                pb.hook_register(5, address,
                                 lambda _, name=label: flag_snapshot(f"dispatch_{name}"), None)
        for label in ("lookup", "cached_active", "unmarked", "mask_done"):
            if label in harness.MARKER_LABELS:
                address = harness.MARKER_CHECK_ADDR + harness.MARKER_LABELS[label]
                pb.hook_register(harness.FONT_BANK, address,
                                 lambda _, name=label: flag_snapshot(f"marker_{name}"), None)
        pb.hook_register(0, harness.MARKER_READ_ADDR,
                         lambda _: flag_snapshot("marker_read_stub"), None)
        pb.hook_register(0, harness.MARKER_READ_ADDR + 3,
                         lambda _: flag_snapshot("marker_byte_load"), None)
        pb.hook_register(0, harness.MARKER_READ_ADDR + 5,
                         lambda _: flag_snapshot("marker_test_bit"), None)
        glyph_trace = []
        done_hook = harness.ROUTINE_ADDR + harness.ASM_LABELS["done"]
        pb.hook_register(0x80, done_hook, lambda _: glyph_trace.append({
            "code": pb.memory[harness.CHAR_CODE],
            "pen": pb.memory[harness.PEN],
            "line": pb.memory[harness.LINE],
            "width": pb.memory[harness.WIDTH],
            "page_drawn": pb.memory[harness.PAGE_DRAWN],
        }) if len(glyph_trace) < 100 else None, None)
        flush_hook = harness.FLUSH_ADDR + harness.FLUSH_LABELS["queue"]
        pb.hook_register(0x80, flush_hook, queue_built, None)
        pb.hook_register(0x00, 0x15F8, executor, None)
        pb.hook_register(0x01, 0x4D10, copy_done, None)
        expected_test_sha1 = hashlib.sha1(test_rom.read_bytes()).hexdigest()
        entry_meta = json.loads(ENTRY_META.read_text(encoding="utf-8")) if ENTRY_META.exists() else {}
        if ENTRY_STATE.is_file() and entry_meta.get("test_rom_sha1") == expected_test_sha1:
            with ENTRY_STATE.open("rb") as state_file:
                pb.load_state(state_file)
        else:
            pb.tick(3200, False)
            nd.press(pb, "start")
            nd.settle(pb)
            nd.press(pb, "a")
        boundary = "timeout"
        # The reusable fixture state is captured at the control dispatcher. A few
        # hundred frames are enough to reach the uploaded dialogue page; keep the
        # bounded loop short so a stalled ROM reports a timeout promptly.
        for _ in range(360):
            pb.tick(1, False)
            if page_capture:
                boundary = "vwf_queue_uploaded"
                break
        # The fast ticks used above upload VRAM without refreshing PyBoy's
        # rendered frame. Render once after the upload for valid visual checks.
        pb.tick(1, True)
        if not page_capture:
            fallback_image = OUT / "control_prefix_timeout.png"
            pb.screen.image.save(fallback_image)
            screenshot = str(fallback_image)
        else:
            image = OUT / "control_prefix_test.png"
            pb.screen.image.save(image)
            screenshot = str(image)
        report = {
            "source_rom_sha1": hashlib.sha1(ROM.read_bytes()).hexdigest(),
            "test_rom_sha1": hashlib.sha1(test_rom.read_bytes()).hexdigest(),
            "test_text": TEST_TEXT,
            "expected_rendered_text": "a name-token glyph followed by ASKED OF FRANCINE.",
            "boundary": boundary,
            "control_calls": control_calls,
            "active_vwf_glyphs": len(active_glyphs),
            "queue_build_count": queue_build_count,
            "drawn_codes": [g["code"] for g in active_glyphs],
            "glyph_entry_state": active_glyphs,
            "glyph_trace": glyph_trace,
            "flag_events": flag_events[:100],
            "dialogue_text_present": dialogue_text_present(pb),
            "state": pb.memory[0xFFD4],
            "screenshot": screenshot,
            "map_capture": map_capture,
            "tile_capture": tile_capture,
            "border_map_intact": bool(map_capture) and
                map_capture[0]["row14"][0] == map_capture[0]["row14"][19] == 0x0E and
                map_capture[0]["row16"][0] == map_capture[0]["row16"][19] == 0x0E,
            "no_crash": 0 < pb.register_file.PC < 0xFE00 and pb.register_file.SP != 0,
        }
        (OUT / "control_prefix_test.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return int(not (boundary == "vwf_queue_uploaded" and control_calls and
                        active_glyphs and
                        report["dialogue_text_present"] and report["no_crash"] and
                        report["border_map_intact"] and tile_capture and
                        tile_capture[0]["top_matches_golden"] and
                        tile_capture[0]["bottom_matches_golden"] and
                        tile_capture[0]["frame_tile_f0_unchanged"]))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
