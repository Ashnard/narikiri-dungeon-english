"""Run a real dialogue page through the live-stream VWF hooks and compare runtime VRAM."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402


def fast_press(pb, button, hold=6, wait=0):
    """Advance controls without refreshing the host window on every emulated frame."""
    pb.button_press(button)
    pb.tick(hold, False)
    pb.button_release(button)
    if wait:
        pb.tick(wait, False)
    pb.tick(1, True)


def fast_settle(pb, max_rounds=100, step=10, need=3):
    """Wait for tilemap stability with rendering disabled during the polling loop."""
    previous, stable, current = None, 0, None
    for _ in range(max_rounds):
        pb.tick(step, False)
        current = nd.text_tiles(pb)
        if current is not None and current == previous:
            stable += 1
            if stable >= need:
                pb.tick(1, True)
                return current
        else:
            stable = 0
        previous = current
    pb.tick(1, True)
    return current


def main() -> int:
    rom = harness.build()
    expected_pages = [harness.golden_tiles(page) for page in harness.TEXT_PAGES]
    pb = nd.new_emulator(rom)
    fixture_data = harness.text_insert.encode("|".join(harness.TEXT_PAGES) + "|") + b"\x00"
    fixture_bank = harness.FONT_BANK
    fixture_ptr = harness.TEXT_ADDR
    fixture_end = fixture_ptr + len(fixture_data)
    decoded_codes = []
    page_controls = []
    decoded_pages = []
    current_page_start = 0
    sources = set()
    expansions = []
    queue_records = []
    executor_events = []
    draw_trace = []
    snapshots = []
    waiting_for_copy = False
    active_vwf_flush = False
    native_fallback_glyphs = 0
    dispatch_trace = []
    border_before = None
    border_tile_f0_before = None
    border_cells = ([(row, col) for row in (13, 17) for col in range(20)] +
                    [(row, col) for row in (14, 16) for col in (0, 1, 18, 19)])

    def read_border():
        return tuple(pb.memory[0x9800 + row * 32 + col] for row, col in border_cells)

    def glyph_dispatch(_):
        nonlocal native_fallback_glyphs
        bank = pb.memory[0xC706]
        ptr = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
        if len(dispatch_trace) < 24:
            dispatch_trace.append((bank, ptr, pb.register_file.B))
        if bank == fixture_bank and fixture_ptr <= ptr < fixture_end:
            decoded_codes.append(pb.register_file.B)
        elif not (bank == harness.SOURCE_TEXT_ADDR // 0x4000 and
                  ptr == 0x4000 + (harness.SOURCE_TEXT_ADDR & 0x3FFF) + 1):
            native_fallback_glyphs += 1

    pb.hook_register(5, 0x40BB, glyph_dispatch, None)
    for label in ("glyph_entry", "check_fixture", "stock_glyph"):
        address = harness.DISPATCH_ADDR + harness.DISPATCH_LABELS.get(label, 0)
        pb.hook_register(5, address, lambda _, name=label: dispatch_trace.append(name)
                         if len(dispatch_trace) < 40 else None, None)
    def page_control(_):
        nonlocal current_page_start
        page_controls.append(pb.register_file.PC)
        decoded_pages.append(decoded_codes[current_page_start:])
        current_page_start = len(decoded_codes)

    pb.hook_register(5, harness.DISPATCH_ADDR + harness.DISPATCH_LABELS["page_entry"], page_control, None)

    def queue_built(_):
        nonlocal border_before, border_tile_f0_before, active_vwf_flush
        if border_before is None:
            border_before = read_border()
            border_tile_f0_before = bytes(pb.memory[0x8F00:0x8F10])
        active_vwf_flush = True
        expansions.append((pb.memory[harness.LINE], bytes(pb.memory[harness.LINE_TILES:harness.LINE_TILES + 0x200])))

    pb.hook_register(0x80, FLUSH_HOOK := (harness.FLUSH_ADDR + harness.FLUSH_LABELS["queue"]), queue_built, None)
    flush_return = harness.FLUSH_ADDR + len(harness.live_flush_routine()) - 1
    def capture_queue(_):
        if len(queue_records) < 8:
            queue_records.append({
                "frame": pb.frame_count,
                "head": bytes(pb.memory[harness.STREAM_WRAM:harness.STREAM_WRAM + 32]).hex(),
                "first_source": hex(pb.memory[harness.STREAM_WRAM + 2] |
                                     (pb.memory[harness.STREAM_WRAM + 3] << 8)),
            })
    pb.hook_register(0x80, flush_return, capture_queue, None)
    def draw_trace_hook(_):
        if len(draw_trace) < 75:
            r = pb.register_file
            draw_trace.append((pb.memory[harness.CHAR_CODE], pb.memory[harness.PEN],
                               pb.memory[harness.WIDTH], pb.memory[harness.WORD_WIDTH],
                               pb.memory[harness.LINE], pb.memory[0xC704], pb.memory[0xC705]))
    pb.hook_register(0x80, 0x4000 + harness.ASM_LABELS["draw"], draw_trace_hook, None)

    def executor(_):
        nonlocal waiting_for_copy
        hl = pb.register_file.HL
        source = pb.memory[hl + 2] | (pb.memory[hl + 3] << 8)
        if len(executor_events) < 16:
            executor_events.append({"pc": pb.register_file.PC, "hl": hl,
                                    "source": f"{source:04X}",
                                    "queue": (pb.memory[0xC748] | (pb.memory[0xC749] << 8))})
        if active_vwf_flush and 0 <= source - harness.LINE_TILES < 0x200 and not (source & 0x0F):
            sources.add(source)
            if source == harness.LINE_TILES + 0x1E0:
                waiting_for_copy = True

    def tile_copy_done(_):
        nonlocal waiting_for_copy, active_vwf_flush
        if waiting_for_copy:
            tiles = ([bytes(pb.memory[0x8E00 + i * 16:0x8E10 + i * 16]) for i in range(16)] +
                     [bytes(pb.memory[0x8F10 + i * 16:0x8F20 + i * 16]) for i in range(15)])
            top = [pb.memory[0x9800 + 14 * 32 + col] for col in range(20)]
            bottom = [pb.memory[0x9800 + 16 * 32 + col] for col in range(20)]
            snapshots.append((tiles, top, bottom, read_border(), bytes(pb.memory[0x8F00:0x8F10])))
            pb.screen.image.save(harness.OUT / f"runtime_page_{len(snapshots)}.png")
            waiting_for_copy = False
            active_vwf_flush = False

    pb.hook_register(0x00, 0x15F8, executor, None)
    pb.hook_register(0x01, 0x4D10, tile_copy_done, None)
    # Batch the fixed boot interval into one PyBoy call; keep the same frame count and input sequence.
    pb.tick(3200, False)
    fast_press(pb, "start")
    fast_settle(pb)
    fast_press(pb, "a")
    fast_settle(pb)
    for page_index in range(len(harness.TEXT_PAGES)):
        if page_index and pb.memory[0xFFD4] == 8:
            fast_press(pb, "a")
        for _ in range(120):
            if len(snapshots) >= page_index + 1 and pb.memory[0xFFD4] == 8:
                break
            pb.tick(10, False)
        if len(snapshots) >= page_index + 1:
            pb.tick(1, True)
            pb.screen.image.save(harness.OUT / f"runtime_page_{page_index + 1}.png")
    first_page = snapshots[0][0] if snapshots else [
        bytes(pb.memory[0x8E00 + i * 16:0x8E10 + i * 16]) for i in range(32)]
    second_page = snapshots[1][0] if len(snapshots) >= 2 else []
    third_page = snapshots[2][0] if len(snapshots) >= 3 else []
    expected_fixture_tiles = [page[:31] for page in expected_pages]
    expected_blob = b"".join(expected_fixture_tiles[0])
    expected_second_blob = b"".join(expected_fixture_tiles[1])
    expected_scratch_blob = b"".join(expected_pages[0])
    scratch = expansions[0][1] if expansions else b""
    maps_match = (len(snapshots) >= len(harness.TEXT_PAGES) and all(
        snap[1][2:18] == list(range(0xE0, 0xF0)) and
        snap[2][2:17] == list(range(0xF1, 0x100)) for snap in snapshots[:len(harness.TEXT_PAGES)]))
    borders_match = (border_before is not None and len(snapshots) >= len(harness.TEXT_PAGES) and
                     all(snap[3] == border_before for snap in snapshots[:len(harness.TEXT_PAGES)]))
    expected_sources = set(range(harness.LINE_TILES, harness.LINE_TILES + 0x1F0, 16))
    mismatch_first = [i for i, (a, b) in enumerate(zip(first_page, expected_fixture_tiles[0])) if a != b]
    mismatch_second = [i for i, (a, b) in enumerate(zip(second_page, expected_fixture_tiles[1])) if a != b]
    mismatch_third = [i for i, (a, b) in enumerate(zip(third_page, expected_fixture_tiles[2])) if a != b]
    border_tile_f0_unchanged = (border_tile_f0_before is not None and len(snapshots) >= len(harness.TEXT_PAGES)
                                and all(snap[4] == border_tile_f0_before
                                        for snap in snapshots[:len(harness.TEXT_PAGES)]))
    report = {
        "final_state": pb.memory[0xFFD4],
        "final_pc": pb.register_file.PC,
        "executor_events": executor_events,
        "final_image": str(harness.OUT / "runtime_final.png"),
        "game_decoded_glyphs": len(decoded_codes),
        "decoded_first_page_matches": (
            decoded_codes[:len(harness.TEXT)] == list(harness.text_codes(harness.TEXT))),
        "decoded_second_page_matches": len(decoded_pages) > 1 and decoded_pages[1] == list(harness.text_codes(harness.TEXT_PAGES[1])),
        "decoded_third_page_matches": (
            (len(decoded_pages) > 2 and decoded_pages[2] == list(harness.text_codes(harness.TEXT_PAGES[2]))) or
            (len(decoded_codes) >= current_page_start + len(harness.text_codes(harness.TEXT_PAGES[2])) and
             decoded_codes[current_page_start:current_page_start + len(harness.text_codes(harness.TEXT_PAGES[2]))]
             == list(harness.text_codes(harness.TEXT_PAGES[2])))),
        "page_control_flushes": len(page_controls),
        "queue_records": queue_records,
        "runtime_wrapped_first_page_to_line_2": bool(expansions and expansions[0][0] == 1),
        "first_expanded_scratch_matches_golden": scratch == expected_scratch_blob,
        "all_31_executor_sources_seen": sources == expected_sources,
        "vram_snapshots_after_page_uploads": len(snapshots),
        "native_fallback_glyphs_after_fixture": native_fallback_glyphs,
        "dispatch_trace": dispatch_trace,
        "draw_trace_first_8": draw_trace[:8],
        "map_rows_match": maps_match,
        "page_map_rows": [{"row14": snap[1], "row16": snap[2]} for snap in snapshots[:3]],
        "border_map_cells_before": list(border_before or ()),
        "border_map_cells_after": [list(snap[3]) for snap in snapshots[:3]],
        "first_page_tile_mismatches": mismatch_first,
        "second_page_tile_mismatches": mismatch_second,
        "third_page_tile_mismatches": mismatch_third,
        "textbox_border_map_unchanged": borders_match,
        "shared_f0_border_tile_unchanged": border_tile_f0_unchanged,
        "first_actual_vram_sha1": hashlib.sha1(b"".join(first_page)).hexdigest(),
        "second_actual_vram_sha1": hashlib.sha1(b"".join(second_page)).hexdigest(),
        "third_actual_vram_sha1": hashlib.sha1(b"".join(third_page)).hexdigest(),
        "golden_tile_sha1": hashlib.sha1(expected_blob).hexdigest(),
        "second_golden_tile_sha1": hashlib.sha1(expected_second_blob).hexdigest(),
    }
    pb.screen.image.save(harness.OUT / "runtime_final.png")
    print(json.dumps(report, indent=2))
    pb.stop(save=False)
    return 0 if (len(decoded_codes) >= len(harness.text_codes(harness.TEXT)) and report["decoded_first_page_matches"]
                 and report["decoded_second_page_matches"] and report["decoded_third_page_matches"]
                 and len(page_controls) >= 2 and len(expansions) >= 3 and expansions[0][0] == 1
                 and scratch == expected_scratch_blob
        and sources == expected_sources and len(snapshots) >= 3 and maps_match and borders_match
                 and border_tile_f0_unchanged
                 and not mismatch_first and not mismatch_second and not mismatch_third) else 1


if __name__ == "__main__":
    raise SystemExit(main())
