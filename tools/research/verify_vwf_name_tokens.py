"""Resume the cold route at name entry and exercise the following name-token pages."""
from __future__ import annotations

import json
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402
from progress_vwf_name import (  # noqa: E402
    content_ink,
    dialogue_text_present,
    name_buffer,
    name_keyboard_open,
    wait_dialogue_boundary,
    wait_frames,
)

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
STATE = ROOT / "work" / "vwf" / "name_keyboard.state"
OUT = ROOT / "work" / "vwf"


def vwf_byte(pb, address):
    old_bank = pb.memory[0xFF70] & 0x07
    pb.memory[0xFF70] = harness.VWF_WRAM_BANK
    value = pb.memory[address]
    pb.memory[0xFF70] = old_bank or 1
    return value


def snapshot(pb, name):
    path = OUT / f"name_token_{name}.png"
    pb.screen.image.save(path)
    ptr = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
    bank = pb.memory[0xC706]
    source_file = bank * 0x4000 + ptr - 0x4000 if bank else ptr
    # The prompt arrow animates over the bottom-right frame tile (row 17, col 18).
    # Compare the stable frame cells and corners; the prompt overlay is checked visually.
    border_positions = ([(row, col) for row in (13, 17) for col in range(20)
                         if not (row == 17 and col == 18)] +
                        [(row, col) for row in (14, 16) for col in (0, 1, 18, 19)])
    border = [pb.memory[0x9800 + row * 32 + col] for row, col in border_positions]
    map_top = bytes(pb.memory[0x99C2:0x99D2]).hex()
    map_bottom = bytes(pb.memory[0x9A02:0x9A12]).hex()
    content_sig = hashlib.sha1(pb.screen.image.crop((3, 106, 157, 136)).tobytes()).hexdigest()
    scratch = {"vwf_active": vwf_byte(pb, harness.PAGE_ACTIVE),
               "vwf_checked": vwf_byte(pb, harness.PAGE_CHECKED),
               "line": vwf_byte(pb, harness.LINE), "pen": vwf_byte(pb, harness.PEN)}
    return {
        "image": str(path),
        "content_signature": content_sig,
        "scene_border": border,
        "top_text_map": map_top,
        "bottom_text_map": map_bottom,
        "state": pb.memory[0xFFD4],
        "source_bank": bank,
        "source_pointer": f"{ptr:04X}",
        "source_file_offset": f"{source_file:06X}",
        **scratch,
        "name_buffer": name_buffer(pb).decode("ascii", errors="replace"),
        "content_ink": content_ink(pb),
        "dialogue_text_present": dialogue_text_present(pb),
        "active_vwf_glyphs": len(VWF_TRACE),
        "active_vwf_sources": VWF_TRACE[-40:],
        "glyph_dispatch_tail": GLYPH_TRACE[-32:],
    }


def main() -> int:
    if not ROM.is_file() or not STATE.is_file():
        raise FileNotFoundError("build the VWF ROM and run progress_vwf_name.py first")
    harness.full_dispatch_routine()
    harness.marker_check_routine()
    pb = nd.new_emulator(ROM)
    try:
        with STATE.open("rb") as state_file:
            pb.load_state(state_file)

        vwf_glyphs = []
        all_glyphs = []
        marker_trace = []
        bitmap_reads = []
        global VWF_TRACE
        VWF_TRACE = vwf_glyphs
        global GLYPH_TRACE
        GLYPH_TRACE = all_glyphs
        def trace_glyph(_):
            ptr = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
            active = vwf_byte(pb, harness.PAGE_ACTIVE)
            item = {
                "code": int(pb.register_file.B),
                "bank": pb.memory[0xC706],
                "pointer": f"{ptr:04X}",
                "page_active": active,
                "rom_offset": (f"{pb.memory[0xC706] * 0x4000 + ptr - 0x4000:06X}"
                               if 0x4000 <= ptr < 0x8000 else None),
            }
            all_glyphs.append(item)
            if item["page_active"] == 0x5A:
                vwf_glyphs.append(item)

        pb.hook_register(5, 0x40BB, trace_glyph, None)

        def trace_bitmap_read(_):
            ptr = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
            if pb.memory[0xC706] == 40 and 0x5D70 <= ptr <= 0x5DE0:
                regs = pb.register_file
                bitmap_reads.append({"frame": pb.frame_count, "pointer": f"{ptr:04X}",
                    "a": f"{regs.A:02X}", "bc": f"{regs.B:02X}{regs.C:02X}",
                    "de": f"{regs.D:02X}{regs.E:02X}", "hl": f"{regs.HL:04X}",
                    "rom_bank": pb.memory[0x2100]})

        pb.hook_register(0, harness.MARKER_READ_ADDR, trace_bitmap_read, None)
        pb.hook_register(0, harness.MARKER_READ_ADDR + 6,
                         lambda _: trace_bitmap_read(_), None)
        for label in ("lookup", "cached_active", "unmarked", "mask_done"):
            if label in harness.MARKER_LABELS:
                address = harness.MARKER_CHECK_ADDR + harness.MARKER_LABELS[label]
                def marker_event(_, marker_label=label):
                    ptr = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
                    active = vwf_byte(pb, harness.PAGE_ACTIVE)
                    checked = vwf_byte(pb, harness.PAGE_CHECKED)
                    drawn = vwf_byte(pb, harness.PAGE_DRAWN)
                    marker_trace.append({
                        "label": marker_label,
                        "frame": pb.frame_count,
                        "bank": pb.memory[0xC706],
                        "pointer": f"{ptr:04X}",
                        "rom_offset": f"{pb.memory[0xC706] * 0x4000 + ptr - 0x4000:06X}"
                            if 0x4000 <= ptr < 0x8000 else None,
                        "active": active,
                        "checked": checked,
                        "drawn": drawn,
                        "af": f"{pb.register_file.A:02X}{pb.register_file.F:02X}",
                        "bc": f"{pb.register_file.B:02X}{pb.register_file.C:02X}",
                        "de": f"{pb.register_file.D:02X}{pb.register_file.E:02X}",
                        "hl": f"{pb.register_file.HL:04X}",
                    })
                pb.hook_register(harness.FONT_BANK, address, marker_event, None)

        wait_frames(pb, 120)
        nd.press(pb, "right", hold=6, wait=10)
        nd.press(pb, "down", hold=6, wait=10)
        nd.press(pb, "a")
        nd.settle(pb)
        nd.press(pb, "a")
        nd.settle(pb)
        nd.press(pb, "a")
        nd.settle(pb)
        wait_frames(pb, 120)
        if name_keyboard_open(pb):
            nd.press(pb, "down")
            nd.press(pb, "a")
            wait_dialogue_boundary(pb, timeout=2400)
        wait_frames(pb, 120)
        first = snapshot(pb, "after_submit")

        # Advance past THE GIRL IS {04DA}; the next boundary asks for the boy's name.
        nd.press(pb, "a")
        boundary = wait_dialogue_boundary(pb, timeout=2400)
        boy_keyboard_reached = boundary == "keyboard" or name_keyboard_open(pb)
        if boy_keyboard_reached:
            # Accept the default DIO, activate the selected DONE key, then accept its confirmation.
            nd.press(pb, "a")
            nd.settle(pb)
            wait_frames(pb, 120)
            if name_keyboard_open(pb):
                nd.press(pb, "a")
                nd.settle(pb)
                wait_frames(pb, 120)
                if name_keyboard_open(pb):
                    nd.press(pb, "a")
            boy_boundary = wait_dialogue_boundary(pb, timeout=2400)
        else:
            boy_boundary = boundary
        wait_frames(pb, 150)
        second = snapshot(pb, "boy_name_page")
        following_pages = []
        for index, label in enumerate(("they_came", "strange_night", "what_wonders",
                                       "await_them_now"), start=1):
            vwf_glyphs.clear()
            previous_pointer = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
            nd.press(pb, "a")
            # Camera-scene page queues transfer 31 VWF tiles at the native
            # three-record cadence; wait for the screen to finish updating.
            wait_frames(pb, 150)
            pointer = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
            plain_boundary = "page" if pointer != previous_pointer and pb.memory[0xFFD4] == 8 else "timeout"
            page = snapshot(pb, label)
            page["vwf_hook_glyphs"] = len(vwf_glyphs)
            page["boundary"] = plain_boundary
            following_pages.append(page)
        report = {
            "boy_keyboard_reached": boy_keyboard_reached,
            "boy_keyboard_closed": not name_keyboard_open(pb),
            "boy_boundary": boy_boundary,
            "name_buffer": name_buffer(pb).decode("ascii", errors="replace"),
            "first_page": first,
            "next_boundary": boundary,
            "boy_name_page": second,
            "following_cutscene_pages": following_pages,
            "marker_trace": marker_trace[:300],
            "bitmap_reads": bitmap_reads[:300],
            "no_crash": 0 < pb.register_file.PC < 0xFE00 and pb.register_file.SP != 0,
        }
        (OUT / "name_token_route.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return int(not (boy_keyboard_reached and report["boy_keyboard_closed"] and
                        first["dialogue_text_present"] and boy_boundary == "page" and
                        second["dialogue_text_present"] and len(following_pages) == 4 and
                        all(page["dialogue_text_present"] and page["boundary"] == "page" and
                            page["vwf_hook_glyphs"] > 0 for page in following_pages) and
                        len({page["content_signature"] for page in following_pages}) == 4 and
                        all(page["scene_border"] == first["scene_border"] for page in following_pages) and
                        report["no_crash"]))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
