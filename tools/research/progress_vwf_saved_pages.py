"""Walk later saved story checkpoints and report font mode and frame invariants.

Example:
    python -X utf8 tools/research/progress_vwf_saved_pages.py --state story_vwf_deeper --pages 8
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]

import nd  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
ROM_BYTES: bytes = b""
STATE_DIR = ROOT / "work" / "vwf"
OUT = ROOT / "work" / "vwf" / "later_story_walk"


def border_cells(pb: object, upper: bool) -> tuple[int, ...]:
    tilemap = pb.tilemap_background
    del upper  # Camera scroll alone cannot identify the location of the box.
    cells = ([(row, col) for row in (0, 4) for col in range(20)] +
             [(row, col) for row in (1, 2, 3) for col in (0, 1, 18, 19)])
    origin_y = int(pb.memory[0xC741])
    origin_x = int(pb.memory[0xC742])
    return tuple(tilemap.tile_identifier((col + origin_x) % 32, (row + origin_y) % 32)
                 for row, col in cells)


def source_gap(previous: dict[str, int] | None,
               current: dict[str, int]) -> bytes:
    """Return direct-ROM bytes skipped between adjacent glyph-dispatch callbacks."""
    if previous is None or previous["bank"] != current["bank"]:
        return b""
    bank = current["bank"]
    start_ptr, end_ptr = previous["ptr"], current["ptr"]
    if end_ptr <= start_ptr + 1:
        return b""
    bank_file = bank * 0x4000
    # C707:C708 points past the byte currently being dispatched, so the
    # skipped control span starts at the previous event's pointer value.
    start = bank_file + start_ptr - 0x4000
    end = bank_file + end_ptr - 0x4000
    return ROM_BYTES[start:end] if 0 <= start < end <= len(ROM_BYTES) else b""


def main() -> int:
    global ROM_BYTES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", action="append", required=True,
                        help="checkpoint name in work/vwf, or a state path relative to the project root")
    parser.add_argument("--pages", type=int, default=8,
                        help="maximum completed dialogue pages to capture per checkpoint")
    parser.add_argument("--rom", type=Path, default=ROM, help="ROM build to replay")
    args = parser.parse_args()
    rom = args.rom if args.rom.is_absolute() else ROOT / args.rom
    if not rom.is_file():
        raise FileNotFoundError(f"build {rom.name} first")
    ROM_BYTES = rom.read_bytes()
    if args.pages < 1:
        parser.error("--pages must be positive")
    OUT.mkdir(parents=True, exist_ok=True)
    harness.full_dispatch_routine()
    harness.live_flush_routine()
    harness.live_glyph_routine(harness.WORD_MEASURE_ADDR, harness.PAGE_DRAWN)
    harness.marker_check_routine()
    glyph_map = harness.glyph_for_encoded_code()
    result: dict[str, object] = {
        "rom_sha1": hashlib.sha1(ROM_BYTES).hexdigest(),
        "checkpoints": [],
    }

    for checkpoint in args.state:
        state_arg = Path(checkpoint)
        if state_arg.suffix.lower() == ".state":
            state = state_arg if state_arg.is_absolute() else ROOT / state_arg
            checkpoint_name = state_arg.stem
        else:
            state = STATE_DIR / f"{checkpoint}.state"
            checkpoint_name = checkpoint
        if not state.is_file():
            raise FileNotFoundError(f"checkpoint not found: {state}")
        pb = nd.new_emulator(rom)
        pb.set_emulation_speed(0)
        glyphs: list[dict[str, int]] = []
        def glyph_hook(_context: object) -> None:
            old_svbk = pb.memory[0xFF70] & 7
            pb.memory[0xFF70] = harness.VWF_WRAM_BANK
            active = int(pb.memory[harness.PAGE_ACTIVE])
            line = int(pb.memory[harness.LINE])
            pb.memory[0xFF70] = old_svbk or 1
            glyphs.append({"code": int(pb.register_file.B), "active": active, "line": line,
                           "bank": int(pb.memory[0xC706]),
                           "ptr": int(pb.memory[0xC707]) | (int(pb.memory[0xC708]) << 8)})
        pb.hook_register(5, 0x40BB, glyph_hook, None)
        pages: list[dict[str, object]] = []
        first_border_by_group: dict[tuple[str, int], tuple[int, ...]] = {}
        first_f0_by_group: dict[tuple[str, int], bytes] = {}
        try:
            with state.open("rb") as stream:
                pb.load_state(stream)
            for page_index in range(args.pages):
                # Saved checkpoints are normally already in the page-ready state.
                # If not, let the current page finish typing before capturing it.
                ready = False
                for _ in range(3600):
                    if int(pb.memory[0xFFD4]) == 8:
                        ready = True
                        break
                    pb.tick(1, False)
                if not ready:
                    break
                # Let the VBlank copy queue drain before the capture. A state-8
                # boundary can precede the final tile upload by a frame.
                pb.tick(29, False)
                pb.tick(1, True)
                origin_screen_row = (int(pb.memory[0xC741]) - int(pb.memory[0xFF42]) // 8) & 31
                upper = origin_screen_row < 7
                layout = "upper" if upper else "lower"
                source_bank = int(pb.memory[0xC706])
                border_group = (layout, source_bank)
                before = border_cells(pb, upper)
                first_border_by_group.setdefault(border_group, before)
                events = glyphs[:]
                glyphs.clear()
                # Track the renderer's live line as well as the glyph codes. Flattening
                # these into one string makes a hard page break look like a row of bad
                # tiles when the golden renderer compares it as a single line.
                rendered_lines = ["", ""]
                previous_event = None
                forced_line = 0
                has_dynamic_insertion = False
                for event in events:
                    # Some engine control handlers update the VWF line state one
                    # glyph after consuming a hard break. The source stream is the
                    # authority for this byte, so place that glyph on the next line.
                    skipped = source_gap(previous_event, event)
                    if 0x01 in skipped:
                        forced_line = 1
                    if any(code in skipped for code in (0x04, 0x05, 0x06)):
                        has_dynamic_insertion = True
                    # The hook runs before drawing the current glyph. When the
                    # preceding glyph caused automatic wrapping, its recorded
                    # line is still the old line even though it was drawn on
                    # the new one. Explicit source breaks are handled above.
                    if (previous_event is not None and not forced_line
                            and event["line"] > previous_event["line"]
                            and rendered_lines[0]):
                        rendered_lines[1] += rendered_lines[0][-1]
                        rendered_lines[0] = rendered_lines[0][:-1]
                    line_index = max(forced_line, min(max(int(event["line"]), 0), 1))
                    rendered_lines[line_index] += glyph_map.get(event["code"], "?")
                    previous_event = event
                rendered_text = "\n".join(line.rstrip() for line in rendered_lines).rstrip("\n")
                old_vram_bank = pb.memory[0xFF4F] & 1
                pb.memory[0xFF4F] = 0
                frame_f0 = bytes(pb.memory[0x8F00:0x8F10])
                first_f0_by_group.setdefault(border_group, frame_f0)
                actual_tiles = ([bytes(pb.memory[0x8E00 + i * 16:0x8E10 + i * 16])
                                 for i in range(16)] +
                                [bytes(pb.memory[0x8F10 + i * 16:0x8F20 + i * 16])
                                 for i in range(15)])
                expected_text = rendered_text.replace("\n", "{01}")
                expected_tiles = harness.golden_tiles(expected_text)[:31] if rendered_text else []
                tile_mismatches = (None if has_dynamic_insertion else
                                   [index for index, pair in enumerate(zip(actual_tiles, expected_tiles))
                                    if pair[0] != pair[1]])
                tilemap = pb.tilemap_background
                vwf_map_cells = [(row, col, tilemap.tile_identifier(col, row))
                                 for row in range(32) for col in range(32)
                                 if 0xE0 <= tilemap.tile_identifier(col, row) <= 0xFF]
                text_rows = ((int(pb.memory[0xC741]) + 1) & 31,
                             (int(pb.memory[0xC741]) + 3) & 31)
                attribute_rows = []
                pb.memory[0xFF4F] = 1
                for row in text_rows:
                    attribute_rows.append([int(pb.memory[0x9800 + row * 32 + col])
                                           for col in range(32)])
                pb.memory[0xFF4F] = old_vram_bank
                image_path = OUT / f"{checkpoint_name}_{page_index + 1:02}.png"
                pb.screen.image.save(image_path)
                pages.append({
                    "index": page_index + 1,
                    "state": int(pb.memory[0xFFD4]),
                    "source_bank": int(pb.memory[0xC706]),
                    "source_ptr": f"{(pb.memory[0xC707] | (pb.memory[0xC708] << 8)):04X}",
                    "glyphs": len(events),
                    "vwf_glyphs": sum(event["active"] == 0x5A for event in events),
                    "native_glyphs": sum(event["active"] != 0x5A for event in events),
                    "rendered_text": rendered_text,
                    "glyph_trace": events,
                    "layout": layout,
                    "scx": int(pb.memory[0xFF43]),
                    "scy": int(pb.memory[0xFF42]),
                    "visible_ink": sum(1 for pixel in pb.screen.image.convert("RGB").getdata()
                                        if max(pixel) < 64),
                    # The down-arrow occupies this border cell and animates between
                    # two tile IDs while waiting for input. Compare every other frame
                    # cell exactly; a changed box edge still fails this check.
                    "border_matches_first_page": tuple(
                        tile for index, tile in enumerate(before) if index != 38
                    ) == tuple(
                        tile for index, tile in enumerate(first_border_by_group[border_group]) if index != 38
                    ),
                    "border_compare_group": f"{layout}/bank-{source_bank:02X}",
                    "shared_f0_matches_first_page": frame_f0 == first_f0_by_group[border_group],
                    "border_signature": list(before),
                    "vwf_map_cells": vwf_map_cells,
                    "text_attribute_rows": attribute_rows,
                    "tile_mismatches": tile_mismatches,
                    "tile_comparison_skipped": "dynamic source insertion" if has_dynamic_insertion else None,
                    "image": str(image_path),
                })
                # Clear events produced while advancing to the next page.
                pb.button_press("A")
                pb.tick(6, False)
                pb.button_release("A")
                left_ready = False
                for _ in range(1800):
                    pb.tick(1, False)
                    state_value = int(pb.memory[0xFFD4])
                    if state_value != 8:
                        left_ready = True
                    if left_ready and state_value == 8:
                        break
            result["checkpoints"].append({"name": checkpoint_name, "state_path": str(state), "pages": pages,
                                          "final_state": int(pb.memory[0xFFD4])})
            with (STATE_DIR / f"{checkpoint_name}_walk_end.state").open("wb") as stream:
                pb.save_state(stream)
        except Exception as error:
            result["checkpoints"].append({"name": checkpoint_name, "state_path": str(state),
                                          "error": f"{type(error).__name__}: {error}"})
            print(f"skipping {checkpoint_name}: {type(error).__name__}: {error}", file=sys.stderr)
        finally:
            pb.stop(save=False)

    failures = []
    for group in result["checkpoints"]:
        if "error" in group:
            failures.append({"checkpoint": group["name"], "reason": group["error"]})
            continue
        drawn_pages = [page for page in group["pages"] if page["glyphs"]]
        if not drawn_pages:
            failures.append({"checkpoint": group["name"], "reason": "no newly rendered dialogue pages"})
        for page in drawn_pages:
            if (page["native_glyphs"] or page["tile_mismatches"] or
                    not page["border_matches_first_page"] or not page["shared_f0_matches_first_page"]):
                failures.append({"checkpoint": group["name"], "page": page["index"],
                                 "reason": "font/tile/frame invariant failed"})
    result["failures"] = failures
    output = OUT / "report.json"
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"rom_sha1": result["rom_sha1"],
                      "checkpoints": [{"name": group["name"],
                                       "pages": len(group.get("pages", [])),
                                       "error": group.get("error"),
                                       "font_modes": [[page["vwf_glyphs"], page["native_glyphs"]]
                                                      for page in group.get("pages", [])]}
                                      for group in result["checkpoints"]],
                      "failures": failures, "report": str(output)}, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
