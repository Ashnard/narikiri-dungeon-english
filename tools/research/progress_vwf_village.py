"""Advance the saved village dialogue through the name-sensitive passage.

Run after ``tools/build_vwf.py``. This begins at the verified 09C307 dispatch
checkpoint, waits for state 8 (the real page-ready state), and records the
following live pages through the 09C631 dynamic-address line.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]

import nd  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
STATE = ROOT / "work" / "vwf" / "story_04c0_dispatch.state"
OUT = ROOT / "work" / "vwf"


def wait_ready(pb, limit: int = 3600) -> str:
    """Wait for a complete page or a stable non-dialogue state."""
    stable_state = None
    stable = 0
    for _ in range(limit):
        pb.tick(1, False)
        state = int(pb.memory[0xFFD4])
        if state == 8:
            pb.tick(1, True)
            return "page"
        if state in (0, 1, 2, 3, 4, 5, 6):
            stable = stable + 1 if state == stable_state else 0
            stable_state = state
            if stable >= 300:
                pb.tick(1, True)
                return f"state_{state}"
    pb.tick(1, True)
    return "timeout"


def box_ink(pb, upper: bool = False) -> int:
    image = pb.screen.image.convert("RGB")
    y0, y1 = (3, 37) if upper else (107, 139)
    return sum(1 for y in range(y0, y1) for x in range(5, 155)
               if max(image.getpixel((x, y))) < 64)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(ROM)
    pb.set_emulation_speed(0)
    with STATE.open("rb") as state_file:
        pb.load_state(state_file)
    harness.full_dispatch_routine()
    harness.live_flush_routine()
    harness.live_glyph_routine(harness.WORD_MEASURE_ADDR, harness.PAGE_DRAWN)
    harness.marker_check_routine()

    page_glyphs: list[dict[str, object]] = []
    pages: list[dict[str, object]] = []
    target_seen = False
    target_page_record: dict[str, object] | None = None
    glyph_map = harness.glyph_for_encoded_code()
    first_border: dict[str, tuple[int, ...]] = {}
    first_f0: dict[str, bytes] = {}

    def glyph_hook(_context) -> None:
        nonlocal target_seen
        bank = int(pb.memory[0xC706])
        ptr = int(pb.memory[0xC707]) | (int(pb.memory[0xC708]) << 8)
        old_svbk = pb.memory[0xFF70] & 7
        pb.memory[0xFF70] = harness.VWF_WRAM_BANK
        active = int(pb.memory[harness.PAGE_ACTIVE])
        checked = int(pb.memory[harness.PAGE_CHECKED])
        line = int(pb.memory[harness.LINE])
        pb.memory[0xFF70] = old_svbk or 1
        page_glyphs.append({"bank": bank, "ptr": ptr, "code": int(pb.register_file.B),
                            "active": active, "checked": checked, "line": line})
        if bank == 39 and 0x4631 <= ptr < 0x464A:
            target_seen = True

    pb.hook_register(5, 0x40BB, glyph_hook, None)

    for page_index in range(48):
        boundary = wait_ready(pb)
        glyph_events = page_glyphs[:]
        page_glyphs.clear()
        characters = "".join(glyph_map.get(int(event["code"]), "") for event in glyph_events)
        # The greeting was moved into the expanded bank, so its glyphs no longer
        # arrive from bank 39. Recognise the widened copy by its words.
        if "PLEASE TAKE CARE OF ME" in characters:
            target_seen = True
        image_path = OUT / f"village_route_{page_index + 1:02}.png"
        pb.screen.image.save(image_path)
        tilemap = pb.tilemap_background
        upper_layout = int(pb.memory[0xFF42]) >= 64
        layout = "upper" if upper_layout else "lower"
        frame_cells = ([(row, col) for row in (0, 4) for col in range(20)] +
                       [(row, col) for row in (1, 2, 3) for col in (0, 1, 18, 19)]
                       if upper_layout else
                       [(row, col) for row in (13, 17) for col in range(20)] +
                       [(row, col) for row in (14, 16) for col in (0, 1, 18, 19)])
        border = tuple(tilemap.tile_identifier(col, row) for row, col in frame_cells)
        old_vram_bank = pb.memory[0xFF4F] & 1
        pb.memory[0xFF4F] = 0
        frame_f0 = bytes(pb.memory[0x8F00:0x8F10])
        pb.memory[0xFF4F] = old_vram_bank
        if layout not in first_border and boundary == "page":
            first_border[layout] = border
            first_f0[layout] = frame_f0
        old_svbk = pb.memory[0xFF70] & 7
        pb.memory[0xFF70] = harness.VWF_WRAM_BANK
        active_after = int(pb.memory[harness.PAGE_ACTIVE])
        checked_after = int(pb.memory[harness.PAGE_CHECKED])
        line_after = int(pb.memory[harness.LINE])
        pen_after = int(pb.memory[harness.PEN])
        pb.memory[0xFF70] = old_svbk or 1
        starts = [event for event in glyph_events if event["bank"] == 39]
        page_record = {
            "index": page_index + 1,
            "boundary": boundary,
            "state": int(pb.memory[0xFFD4]),
            "source_bank": int(pb.memory[0xC706]),
            "source_ptr": f"{(pb.memory[0xC707] | (pb.memory[0xC708] << 8)):04X}",
            "bank39_source_start": f"{starts[0]['ptr']:04X}" if starts else None,
            "glyphs": characters,
            "vwf_glyphs": sum(event["active"] == 0x5A for event in glyph_events),
            "native_glyphs": sum(event["active"] != 0x5A for event in glyph_events),
            "active_after": active_after,
            "checked_after": checked_after,
            "line_after": line_after,
            "pen_after": pen_after,
            "visible_ink_pixels": box_ink(pb, upper_layout),
            "dialogue_layout": layout,
            "scx": int(pb.memory[0xFF43]),
            "scy": int(pb.memory[0xFF42]),
            "lcdc": int(pb.memory[0xFF40]),
            "wx": int(pb.memory[0xFF4B]),
            "wy": int(pb.memory[0xFF4A]),
            "bg_map_select": 0x9C00 if (int(pb.memory[0xFF40]) & 0x08) else 0x9800,
            "bg_rows": [[tilemap.tile_identifier(col, row) for col in range(20)]
                        for row in range(32)],
            "border_map": border,
            "border_matches_first_dialogue_page": border == first_border.get(layout),
            "shared_f0_matches_first_dialogue_page": frame_f0 == first_f0.get(layout),
            "target_09c631_seen": target_seen,
            "image": str(image_path),
        }
        if target_seen and starts and starts[0]["ptr"] >= 0x4631:
            page_record["source_events"] = glyph_events
        if "PLEASE TAKE CARE OF ME" in characters:
            target_page_record = page_record
        pages.append(page_record)
        if boundary != "page":
            if boundary == "state_1" and not target_seen:
                # This checkpoint's name questionnaire defaults to its first
                # answer; accept it so the trace can reach the selected-address
                # insertion that follows the questions.
                pb.button_press("A")
                pb.tick(6, False)
                pb.button_release("A")
                pb.tick(12, False)
                continue
            if boundary == "state_0" and not target_seen:
                # The village tutorial asks for the adult/player name before
                # offering its form-of-address choices. Enter a short sequence
                # through the visible keyboard to create the eight-byte stress
                # input used to exercise the maximum dynamic-name width.
                pb.tick(120, False)
                nd.press(pb, "right")
                nd.press(pb, "down")
                nd.press(pb, "a")
                nd.settle(pb)
                nd.press(pb, "a")
                nd.settle(pb)
                nd.press(pb, "a")
                nd.settle(pb)
                pb.tick(120, False)
                nd.press(pb, "down")
                nd.press(pb, "a")
                continue
            break
        if (target_seen and page_record["source_bank"] == 39
                and int(page_record["source_ptr"], 16) >= 0x464A):
            break
        pb.button_press("A")
        pb.tick(6, False)
        pb.button_release("A")
        pb.tick(12, False)

    target_page = target_page_record or next(
        (page for page in reversed(pages) if page["target_09c631_seen"]), None)
    target_vwf_ok = bool(target_page and target_page["boundary"] == "page" and
                         target_page["vwf_glyphs"] > 0 and target_page["native_glyphs"] == 0 and
                         target_page["visible_ink_pixels"] > 0 and
                         target_page["border_matches_first_dialogue_page"] and
                         target_page["shared_f0_matches_first_dialogue_page"])
    result = {"rom_sha1": __import__("hashlib").sha1(ROM.read_bytes()).hexdigest(),
              "start_pc": f"{pb.register_file.PC:04X}",
              "start_source": {"bank": 39, "ptr": "4307"},
              "target_seen": target_seen,
              "target_vwf_ok": target_vwf_ok,
              "target_page": target_page,
              "page_count": len(pages),
              "pages": pages,
              "final_state": int(pb.memory[0xFFD4]),
              "final_source_bank": int(pb.memory[0xC706]),
              "final_source_ptr": f"{(pb.memory[0xC707] | (pb.memory[0xC708] << 8)):04X}"}
    (OUT / "village_route_latest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with (OUT / "village_verified_continue.state").open("wb") as stream:
        pb.save_state(stream)
    pb.stop(save=False)
    print(json.dumps({"rom_sha1": result["rom_sha1"], "target_seen": target_seen,
                      "page_count": len(pages), "target_vwf_ok": target_vwf_ok,
                      "target_page": target_page,
                      "final_state": result["final_state"],
                      "final_source_bank": result["final_source_bank"],
                      "final_source_ptr": result["final_source_ptr"]}, indent=2))
    return 0 if target_vwf_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
