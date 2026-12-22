"""Cold-boot the integrated VWF ROM, enter the first name, and capture follow-up boxes."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd
import vwf_rom_harness as harness


OUT = ROOT / "work" / "vwf"
ROM = ROOT / "build" / "topnd_en_vwf.gbc"


def signature(pb):
    image = pb.screen.image.convert("RGB")
    box = image.crop((0, 106, 160, 144))
    ink = sum(1 for pixel in box.get_flattened_data() if max(pixel) < 64)
    return ink, hashlib.sha1(box.tobytes()).hexdigest()[:12]


def name_buffer(pb):
    return bytes(pb.memory[0xD6F1:0xD6F5])


def content_ink(pb):
    image = pb.screen.image.convert("RGB")
    return sum(1 for pixel in image.crop((5, 112, 155, 136)).get_flattened_data()
               if max(pixel) < 64)


def dialogue_text_present(pb):
    image = pb.screen.image.convert("RGB")
    black = lambda y: sum(1 for x in range(3, 158) if max(image.getpixel((x, y))) < 64)
    return (black(107) > 100 and black(139) > 100 and content_ink(pb) > 5)


def name_keyboard_open(pb, states=(1,)):
    image = pb.screen.image.convert("RGB")
    black = lambda y: sum(1 for x in range(3, 158) if max(image.getpixel((x, y))) < 64)
    white = sum(1 for pixel in image.get_flattened_data() if min(pixel) > 220)
    return (pb.memory[0xFFD4] in states and white > 3000 and
            sum(black(y) > 110 for y in range(45, 125)) <= 6 and
            black(3) > 110 and black(19) > 110 and black(43) > 110 and black(131) > 110)


def capture(pb, label, report):
    path = OUT / f"name_progress_{label}.png"
    pb.screen.image.save(path)
    if label == "name_keyboard":
        with (OUT / "name_keyboard.state").open("wb") as state_file:
            pb.save_state(state_file)
    old_svbk = pb.memory[0xFF70] & 0x07
    pb.memory[0xFF70] = harness.VWF_WRAM_BANK
    vwf_state = {"active": pb.memory[harness.PAGE_ACTIVE],
                 "checked": pb.memory[harness.PAGE_CHECKED],
                 "drawn": pb.memory[harness.PAGE_DRAWN],
                 "line": pb.memory[harness.LINE], "pen": pb.memory[harness.PEN],
                 "bitmap_nonzero": sum(value != 0 for value in pb.memory[harness.LINE_BITMAP:harness.LINE_BITMAP + 0x100])}
    pb.memory[0xFF70] = old_svbk or 1
    tm = pb.tilemap_background
    border = {str(row): [tm.tile_identifier(col, row) for col in range(20)]
              for row in (13, 14, 16, 17)}
    report.append({"label": label, "frame": pb.frame_count,
                   "state": pb.memory[0xFFD4], "pc": pb.register_file.PC,
                   "source_bank": pb.memory[0xC706],
                   "source_ptr": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
                   "dialogue_ptr": pb.memory[0xC748] | (pb.memory[0xC749] << 8),
                   "svbk": old_svbk, "vwf_state": vwf_state,
                   "glyphs": pb.memory[0xC704] | (pb.memory[0xC705] << 8),
                   "vwf_active": pb.memory[harness.PAGE_ACTIVE],
                   "vwf_checked": pb.memory[harness.PAGE_CHECKED],
                   "vwf_page_drawn": pb.memory[harness.PAGE_DRAWN],
                   "vwf_line": pb.memory[harness.LINE],
                   "vwf_pen": pb.memory[harness.PEN],
                   "word_width": pb.memory[harness.WORD_WIDTH],
                   "last_char": pb.memory[harness.CHAR_CODE],
                   "glyph_width": pb.memory[harness.WIDTH],
                   "native_x": pb.memory[0xC704],
                   "native_y": pb.memory[0xC705],
                   "scroll_y": pb.memory[0xFF42],
                   "scroll_x": pb.memory[0xFF43],
                   "tile_f0": [int(pb.memory[0x8F00 + i]) for i in range(16)],
                   "lcdc": pb.memory[0xFF40], "stat": pb.memory[0xFF41],
                   "ly": pb.memory[0xFF44],
                   "mbc_rom_bank": pb.memory[0x2100],
                   "sp": pb.register_file.SP,
                   "stack": bytes(pb.memory[pb.register_file.SP:pb.register_file.SP + 16]).hex(),
                   "name_buffer": name_buffer(pb).hex(),
                   "name_group": pb.memory[0xD721],
                   "name_row_selector": pb.memory[0xD48D],
                   "dialogue_content_ink": content_ink(pb),
                   "dialogue_text_present": dialogue_text_present(pb),
                   "border_map_rows": border,
                   "box_ink": signature(pb)[0], "box_sha1": signature(pb)[1],
                   "image": str(path)})


def wait_frames(pb, frames):
    for _ in range(frames):
        pb.tick(1, True)


def wait_dialogue_boundary(pb, timeout=2400):
    """Wait for a fully typed page or the end of the current dialogue state."""
    previous = None
    stable = 0
    keyboard_frames = 0
    for _ in range(timeout):
        pb.tick(1, True)
        if name_keyboard_open(pb):
            keyboard_frames += 1
            if keyboard_frames >= 30:
                return "keyboard"
        else:
            keyboard_frames = 0
        state = pb.memory[0xFFD4]
        if state == 8:
            return "page"
        if state == 7:
            # State 7 is still typing. A stable source pointer can merely be
            # the character delay; the page is ready only after state 8.
            continue
        if state == 6:
            key = (state, signature(pb)[1])
            stable = stable + 1 if key == previous else 0
            previous = key
            # State 6 is the game's blocking dialogue/input wait. Some story
            # transitions intentionally open an empty box here, so requiring
            # visible ink deadlocks the route before name entry.
            if stable >= 480:
                return "page" if dialogue_text_present(pb) else "state"
            continue
        if state != 7:
            key = (state, signature(pb)[1])
            stable = stable + 1 if key == previous else 0
            previous = key
            if stable >= 60:
                return "state"
    return "timeout"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    test_rom = Path(sys.argv[1]) if len(sys.argv) > 1 else ROM
    if not test_rom.is_file():
        raise FileNotFoundError(f"integrated VWF ROM not found: {test_rom}; run tools/build_vwf.py first")
    pb = nd.new_emulator(test_rom)
    pb.set_emulation_speed(0)
    harness.full_dispatch_routine()
    harness.live_flush_routine()
    harness.live_glyph_routine(0x3F1F, harness.PAGE_DRAWN)
    name_glyph_trace = []
    renderer_trace = []
    flush_trace = []
    page_trace = []
    dispatch_trace = []
    routine_trace = []
    measure_trace = []
    reader_trace = []
    state_transition_trace = []
    state_transition_last = {}

    def text_glyph(_):
        code = int(pb.register_file.B)
        old_svbk = pb.memory[0xFF70] & 0x07
        pb.memory[0xFF70] = harness.VWF_WRAM_BANK
        active = pb.memory[harness.PAGE_ACTIVE]
        checked = pb.memory[harness.PAGE_CHECKED]
        line = pb.memory[harness.LINE]
        pen = pb.memory[harness.PEN]
        pb.memory[0xFF70] = old_svbk or 1
        if len(renderer_trace) < 6000:
            renderer_trace.append({"code": code, "active": active,
                                   "checked": checked,
                                   "page_drawn": pb.memory[harness.PAGE_DRAWN],
                                   "line": line, "pen": pen,
                                   "bank": int(pb.memory[0xC706]),
                                   "ptr": f"{(pb.memory[0xC707] | (pb.memory[0xC708] << 8)):04X}"})
        if code in (0x4D, 0x45, 0x4C, 0x41):
            name_glyph_trace.append({"char": chr(code), "active": pb.memory[harness.PAGE_ACTIVE],
                                     "checked": pb.memory[harness.PAGE_CHECKED],
                                     "pen": pb.memory[harness.PEN], "line": pb.memory[harness.LINE],
                                     "bank": int(pb.memory[0xC706]),
                                     "ptr": f"{(pb.memory[0xC707] | (pb.memory[0xC708] << 8)):04X}"})

    pb.hook_register(5, 0x40BB, text_glyph, None)
    transition_checkpoint_saved = False
    def capture_transition_entry(_):
        nonlocal transition_checkpoint_saved
        pointer = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
        if not transition_checkpoint_saved and pb.memory[0xC706] == 40 and pointer == 0x5D92:
            with (OUT / "prologue_transition_entry.state").open("wb") as stream:
                pb.save_state(stream)
            transition_checkpoint_saved = True

    def trace_regs(target, label):
        if len(target) < 2000:
            regs = pb.register_file
            target.append({"label": label, "frame": pb.frame_count,
                           "pc": regs.PC, "sp": regs.SP,
                           "af": (regs.A << 8) | regs.F, "bc": (regs.B << 8) | regs.C,
                           "de": (regs.D << 8) | regs.E, "hl": regs.HL,
                           "source_bank": pb.memory[0xC706],
                           "source_ptr": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
                           "queue_ptr": pb.memory[0xC748] | (pb.memory[0xC749] << 8),
                           "code": pb.memory[harness.CHAR_CODE],
                           "active": pb.memory[harness.PAGE_ACTIVE],
                           "line": pb.memory[harness.LINE], "pen": pb.memory[harness.PEN]})

    pb.hook_register(0x80, harness.ROUTINE_ADDR + harness.ASM_LABELS["done"],
                     lambda _: trace_regs(routine_trace, "glyph_done"), None)
    pb.hook_register(0x00, 0x3F1F,
                     lambda _: trace_regs(measure_trace, "measure_entry"), None)
    for bank, addr, label in ((0, 0x163D, "read_entry"), (0, 0x1649, "read_byte"),
                              (5, 0x4086, "decode_entry"), (5, 0x40B1, "wrap_entry"),
                              (5, 0x40B8, "wrap_return"), (5, 0x4154, "advance_source")):
        def reader_hook(_, name=label):
            trace_regs(reader_trace, name)
            if name == "decode_entry":
                capture_transition_entry(None)
        pb.hook_register(bank, addr, reader_hook, None)
    for bank, addr, label in ((1, 0x4D05, "state8"), (1, 0x4C7F, "state8_handler"),
                              (1, 0x4CDB, "state7_handler"), (5, 0x41E2, "set_state7")):
        def state_hook(_, name=label):
            queue_ptr = pb.memory[0xC748] | (pb.memory[0xC749] << 8)
            signature = (name, pb.memory[0xFFD4], pb.memory[0xC706],
                         pb.memory[0xC707] | (pb.memory[0xC708] << 8), queue_ptr, pb.memory[0xFFB6])
            if state_transition_last.get(name) != signature and len(state_transition_trace) < 1200:
                state_transition_last[name] = signature
                state_transition_trace.append({"hook": name, "frame": pb.frame_count,
                                               "state": pb.memory[0xFFD4],
                                               "source_bank": pb.memory[0xC706],
                                               "source_ptr": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
                                               "dialogue_ptr": queue_ptr,
                                               "queue_head": bytes(pb.memory[queue_ptr:queue_ptr + 12]).hex()
                                                   if 0xC000 <= queue_ptr < 0xE000 else "out_of_wram",
                                               "input": pb.memory[0xFFB6]})
        pb.hook_register(bank, addr, state_hook, None)
    def flush_queue(_):
        if len(flush_trace) < 500:
            flush_trace.append({"frame": pb.frame_count, "pc": pb.register_file.PC,
                                "active": pb.memory[harness.PAGE_ACTIVE],
                                "checked": pb.memory[harness.PAGE_CHECKED],
                                "line": pb.memory[harness.LINE], "pen": pb.memory[harness.PEN],
                                "hl": pb.register_file.HL,
                                "de": (pb.register_file.D << 8) | pb.register_file.E,
                                "bc": (pb.register_file.B << 8) | pb.register_file.C,
                                "stream_head": bytes(pb.memory[harness.LINE_TILES:harness.LINE_TILES + 0x20]).hex()})
    pb.hook_register(0x80, harness.FLUSH_ADDR + harness.FLUSH_LABELS["queue"], flush_queue, None)
    for label in ("wrap_entry", "wrap_vwf", "glyph_entry", "stock_glyph", "page_entry",
                  "stock_page", "term_entry", "native_terminator"):
        if label in harness.DISPATCH_LABELS:
            address = harness.DISPATCH_ADDR + harness.DISPATCH_LABELS[label]
            def dispatch_hook(_, name=label):
                if len(dispatch_trace) < 300:
                    dispatch_trace.append({"label": name, "frame": pb.frame_count,
                                           "active": pb.memory[harness.PAGE_ACTIVE],
                                           "ptr": pb.memory[0xC707] | (pb.memory[0xC708] << 8)})
            pb.hook_register(5, address, dispatch_hook, None)
    for label, address in (("glyph", harness.ROUTINE_ADDR), ("flush", harness.FLUSH_ADDR)):
        def fixed_dispatch_hook(_, name=label):
            dispatch_trace.append({"label": name, "frame": pb.frame_count,
                                   "active": pb.memory[harness.PAGE_ACTIVE]})
            if name == "glyph":
                trace_regs(routine_trace, "glyph_entry")
        pb.hook_register(0x80, address, fixed_dispatch_hook, None)
    report = []
    empty_dialogue_pages = []
    key_read_trace = []
    wait_frames(pb, 3200)
    capture(pb, "boot", report)
    nd.press(pb, "start")
    nd.settle(pb)
    capture(pb, "start_menu", report)
    nd.press(pb, "up")
    nd.settle(pb)
    capture(pb, "new_game_selected", report)
    nd.press(pb, "a")
    wait_dialogue_boundary(pb)
    capture(pb, "after_intro", report)

    # Walk dialogue boundaries until the name keyboard appears. A page is advanced
    # only after the engine reports state 8, so we never depend on a fixed text delay.
    found_keyboard = False
    route_stall = None
    previous_page = None
    repeated_page_count = 0
    # Scroll-gated native pages can preserve more original page boundaries than
    # the all-VWF route, so allow the full prologue to reach the name screen.
    for i in range(160):
        if name_keyboard_open(pb):
            found_keyboard = True
            capture(pb, "name_keyboard", report)
            break
        boundary = wait_dialogue_boundary(pb)
        capture(pb, f"boundary_{i + 1:02}_{boundary}", report)
        if i == 3 and boundary == "page":
            with (OUT / "cold_route_before_blank.state").open("wb") as state_file:
                pb.save_state(state_file)
        if i + 1 == 29:
            with (OUT / "after_boundary29.state").open("wb") as state_file:
                pb.save_state(state_file)
        latest = report[-1]
        page_key = (latest["state"], latest["source_bank"], latest["source_ptr"], latest["box_sha1"])
        repeated_page_count = repeated_page_count + 1 if page_key == previous_page else 0
        previous_page = page_key
        if repeated_page_count >= 3:
            route_stall = {"iteration": i + 1, "state": latest["state"],
                           "source_bank": latest["source_bank"],
                           "source_ptr": f"{latest['source_ptr']:04X}",
                           "screen_sha1": latest["box_sha1"]}
            break
        if boundary == "keyboard":
            found_keyboard = True
            capture(pb, "name_keyboard", report)
            break
        if boundary == "page" and not dialogue_text_present(pb):
            empty_dialogue_pages.append(i + 1)
        if boundary == "timeout":
            break
        if boundary != "page":
            wait_frames(pb, 120)
            if name_keyboard_open(pb):
                found_keyboard = True
                capture(pb, "name_keyboard", report)
                break
        nd.press(pb, "a")
        wait_dialogue_boundary(pb)
        capture(pb, f"dialog_{i + 1:02}", report)
        if not dialogue_text_present(pb):
            with (OUT / "cold_route_blank.state").open("wb") as state_file:
                pb.save_state(state_file)
        if pb.memory[0xFFD4] == 8 and not dialogue_text_present(pb):
            empty_dialogue_pages.append(i + 1)

    # Enter one name glyph, confirm using the screen's DONE control, and verify that
    # the following dialogue still has visible ink in its text area.
    if found_keyboard:
        def key_read(_):
            hl = int(pb.register_file.HL)
            regs = pb.register_file
            key_read_trace.append({"hl": f"{hl:04X}", "code": int(pb.memory[hl]),
                                   "group": int(pb.memory[0xD721]),
                                   "row_selector": int(pb.memory[0xD48D]),
                                   "d": int(regs.D), "e": int(regs.E),
                                   "buffer": name_buffer(pb).hex()})

        pb.hook_register(8, 0x73B2, key_read, None)
        before_name = name_buffer(pb)
        def keyboard_tap(key):
            nd.press(pb, key, hold=6, wait=10)

        # The keyboard opens with the cursor on the name field. Right then down
        # places it on the displayed A key from this initial focus position.
        wait_frames(pb, 120)  # let the keyboard finish its initial draw/transition
        keyboard_tap("right")
        keyboard_tap("down")
        capture(pb, "first_key_selected", report)
        nd.press(pb, "a")
        nd.settle(pb)
        capture(pb, "first_name_key", report)
        name_after = name_buffer(pb)
        # Selecting the name field opens the yes/no confirmation; accept its default.
        nd.press(pb, "a")
        nd.settle(pb)
        capture(pb, "name_confirm_prompt", report)
        nd.press(pb, "a")
        nd.settle(pb)
        wait_frames(pb, 120)
        capture(pb, "name_confirmed", report)
        keyboard_still_open = name_keyboard_open(pb)
        # The name field remains on screen after accepting its prompt. Move down to
        # the DONE control; the game should then resume the prologue dialogue.
        if keyboard_still_open:
            name_glyph_trace.clear()
            nd.press(pb, "down")
            nd.press(pb, "a")
            wait_dialogue_boundary(pb, timeout=2400)
        wait_frames(pb, 120)
        post_name_dialogue = dialogue_text_present(pb)
        capture(pb, "after_name_submit", report)
        with (OUT / "after_name_submit.state").open("wb") as state_file:
            pb.save_state(state_file)
        # Continue beyond the child-intro passage. Keep every glyph source so
        # the report exposes the first later scene that switches to native text.
        renderer_trace.clear()
        post_name_pages = []
        consecutive_empty_pages = 0
        for page_index in range(30):
            trace_start = len(renderer_trace)
            nd.press(pb, "a")
            boundary = wait_dialogue_boundary(pb, timeout=2400)
            capture(pb, f"post_name_{page_index + 1:02}_{boundary}", report)
            if boundary == "keyboard":
                # The second child's name prompt follows the first submitted
                # name. Accept its default (DIO) and keep walking the story.
                nd.press(pb, "down")
                nd.press(pb, "a")
                boundary = wait_dialogue_boundary(pb, timeout=2400)
                capture(pb, f"post_name_{page_index + 1:02}_after_default_name_{boundary}", report)
            page_glyphs = renderer_trace[trace_start:]
            if page_glyphs:
                consecutive_empty_pages = 0
                post_name_pages.append({
                    "index": page_index + 1,
                    "boundary": boundary,
                    "source_bank": page_glyphs[0]["bank"],
                    "source_start": page_glyphs[0]["ptr"],
                    "glyphs": "".join(chr(event["code"]) for event in page_glyphs
                                       if 0x20 <= event["code"] < 0x7F),
                    "vwf_active": page_glyphs[0]["active"],
                    "native_glyphs": sum(event["active"] != 0x5A for event in page_glyphs),
                    "vwf_checked": page_glyphs[0]["checked"],
                    "visible_text": dialogue_text_present(pb),
                    "image": report[-1]["image"],
                })
            else:
                consecutive_empty_pages += 1
            if boundary == "timeout" or consecutive_empty_pages >= 2:
                break
    else:
        before_name = name_after = b""
        keyboard_still_open = post_name_dialogue = False
        post_name_pages = []
    dynamic_name_glyphs = "".join(item["char"] for item in name_glyph_trace)
    story_name_glyphs = "".join(item["char"] for item in name_glyph_trace
                                 if item["bank"] == 40 and item["ptr"].startswith("CA"))
    dynamic_name_rendered = "MELA" in story_name_glyphs
    pc, sp = int(pb.register_file.PC), int(pb.register_file.SP)
    no_crash = 0 < pc < 0xFE00 and sp != 0
    with (OUT / "cold_name_route_end.state").open("wb") as stream:
        pb.save_state(stream)
    pb.stop(save=False)
    result = {"name_keyboard_reached": found_keyboard,
              "first_key_changed_name_buffer": bool(found_keyboard and name_after != before_name),
              "keyboard_still_open_after_confirmation": keyboard_still_open,
              "name_before": before_name.hex(), "name_after_first_key": name_after.hex(),
              "typed_name_is_mela": bool(found_keyboard and name_after == b"MELA"),
              "dynamic_name_glyphs": dynamic_name_glyphs,
              "story_name_glyphs": story_name_glyphs,
              "renderer_trace": renderer_trace,
              "flush_trace": flush_trace,
              "page_trace": page_trace,
              "dispatch_trace": dispatch_trace,
              "routine_trace": routine_trace,
              "measure_trace": measure_trace,
              "reader_trace": reader_trace,
              "state_transition_trace": state_transition_trace,
              "dynamic_name_rendered": dynamic_name_rendered,
              "dynamic_name_glyph_trace": name_glyph_trace,
              "post_name_pages": post_name_pages,
              "post_name_dialogue_has_ink": post_name_dialogue,
              "empty_dialogue_pages": empty_dialogue_pages,
              "route_stall": route_stall,
              "key_read_trace": key_read_trace,
              "post_route_pc": pc, "post_route_sp": sp, "no_crash": no_crash,
              "report": report}
    report_path = OUT / "name_route_latest.json"
    report_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({key: result[key] for key in (
        "name_keyboard_reached", "first_key_changed_name_buffer", "name_before",
        "name_after_first_key", "typed_name_is_mela", "keyboard_still_open_after_confirmation",
        "story_name_glyphs", "dynamic_name_rendered", "post_name_dialogue_has_ink",
        "post_name_pages",
        "empty_dialogue_pages", "route_stall", "no_crash")}, indent=2))
    return 0 if (found_keyboard and name_after == b"MELA" and dynamic_name_rendered and no_crash
                 and not empty_dialogue_pages) else 1


if __name__ == "__main__":
    raise SystemExit(main())
