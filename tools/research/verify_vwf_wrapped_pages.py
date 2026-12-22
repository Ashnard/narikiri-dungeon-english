"""Fast live VWF regression: three page/control transitions from a saved dispatch state."""
from __future__ import annotations

import hashlib
import json
import re
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]

import insert  # noqa: E402
import nd  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
STATE = ROOT / "work" / "vwf" / "control_prefix_entry.state"
OUT = ROOT / "work" / "vwf"
ANCHOR = 0x0A1B0B
STATIC_PAGES = (
    "ASKED OF FRANCINE. THE ANSWER IS WAITING.",
    "PLEASE KEEP THE LIGHTS ALIVE.",
    "WE MUST FIND THE WAY HOME.",
)
EXPECTED_PAGES = ("B " + STATIC_PAGES[0], *STATIC_PAGES[1:])


def make_test_rom(control_code: str, pages: tuple[str, ...] = STATIC_PAGES,
                  explicit_break: bool = False, exact_stream: bool = False) -> Path:
    rom = bytearray(ROM.read_bytes())
    end = rom.find(b"\x00", ANCHOR)
    if end < 0:
        raise RuntimeError("prologue anchor has no terminator")
    separator = " " if control_code.startswith(("{04", "{05", "{06")) else ""
    if exact_stream:
        separator = ""
    page_text = list(pages)
    stream = control_code + separator + "|".join(page_text) + "|"
    encoded = insert.encode(stream) + b"\x00"
    if len(encoded) > end - ANCHOR + 1:
        raise RuntimeError(f"fixture exceeds prologue slot ({len(encoded)} > {end - ANCHOR + 1})")
    for address in range(ANCHOR, end + 1):
        at = harness.MARKER_BASE + (address >> 3)
        rom[at] &= ~(1 << (address & 7))
    rom[ANCHOR:end + 1] = bytes(end + 1 - ANCHOR)
    rom[ANCHOR:ANCHOR + len(encoded)] = encoded
    for offset, code in enumerate(encoded[:-1]):
        if code in (0x03, 0x04, 0x05, 0x06) and offset + 1 < len(encoded):
            address = ANCHOR + offset
        elif 0x20 <= code <= 0x7E or code == 0xA1:
            address = ANCHOR + offset
        else:
            continue
        rom[harness.MARKER_BASE + (address >> 3)] |= 1 << (address & 7)
    harness.checksum(rom)
    suffix = "_explicit_break" if explicit_break else ""
    tag = "pair_context" if "} {" in control_code else (control_code[1:5].lower() if control_code else "heart")
    path = OUT / f"vwf_wrapped_pages_{tag}{suffix}_test.gbc"
    path.write_bytes(rom)
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", choices=("04D9", "03D9", "04C004", "04C005", "04C006", "04C007", "04C009", "05C032", "05C05A", "05C06B", "05C89400", "05C8A800", "05C80004", "05D9", "05DA",
                                               "05C000", "05C80003", "04E8FD", "05E4FE", "05E4FC", "05E803", "05E806", "05E809", "05E83A", "05E8FD", "06E806", "06E800"), default="04D9",
                        help="control at the start of page one; 05C0/05E8 forms insert bank-9 labels, 06E806 inserts a number")
    parser.add_argument("--explicit-break", action="store_true",
                        help="put a stock {01} line break on page two and verify the following page resets")
    parser.add_argument("--numeric-max", action="store_true",
                        help="set the 24-bit signed source for {06E806} to its largest positive value")
    parser.add_argument("--heart", action="store_true",
                        help="start with raw glyph code 0x27 and verify its VWF heart bitmap")
    parser.add_argument("--context-selector", type=lambda value: int(value, 0), default=5,
                        help="selector written to the 05E8 WRAM record (default: 5 / FIGHTR)")
    parser.add_argument("--pair-context", action="store_true",
                        help="test 05E803 and 05E806 together on one page")
    parser.add_argument("--second-context-selector", type=lambda value: int(value, 0), default=89,
                        help="second 05E4 selector for --pair-context (default: 89)")
    parser.add_argument("--translation-address", type=lambda value: int(value, 0),
                        help="replay the translated pages at this source address (e.g. 0x08051D)")
    parser.add_argument("--page-start", type=int, default=0)
    parser.add_argument("--page-count", type=int)
    parser.add_argument("--completion-notice", action="store_true",
                        help="replay the built completion notice, including its embedded zero operand")
    parser.add_argument("--item-notice", action="store_true",
                        help="replay the production three-item award stream and its marker bits")
    parser.add_argument("--name-end", action="store_true",
                        help="regress consecutive ROM names with no suffix before the page break")
    parser.add_argument("--floor-notice", action="store_true",
                        help="replay production floor-item award text and marker bits")
    parser.add_argument("--floor-selector", type=int, default=0,
                        help="floor-item table entry for --floor-notice (0..57)")
    parser.add_argument("--personality-selector", type=int, default=0,
                        help="personality label entry for prefix 05C80003 (0..17)")
    args = parser.parse_args()
    if not 0 <= args.personality_selector < 18 or (args.personality_selector and args.prefix != "05C80003"):
        parser.error("--personality-selector requires prefix 05C80003 and index 0..17")
    if args.floor_notice and args.prefix != "05C80004":
        parser.error("--floor-notice requires --prefix 05C80004")
    if not 0 <= args.floor_selector < 58 or (args.floor_selector and not args.floor_notice):
        parser.error("--floor-selector requires --floor-notice and an index from 0 to 57")
    if args.name_end and args.prefix != "03D9":
        parser.error("--name-end requires --prefix 03D9")
    if args.item_notice and (args.prefix != "05C8A800" or args.completion_notice):
        parser.error("--item-notice requires --prefix 05C8A800")
    if args.completion_notice and (args.prefix != "03D9" or args.translation_address is not None):
        parser.error("--completion-notice requires --prefix 03D9 and no translation address")
    if args.numeric_max and args.prefix != "06E806":
        parser.error("--numeric-max requires --prefix 06E806")
    if args.heart and (args.explicit_break or args.numeric_max):
        parser.error("--heart cannot be combined with other fixture modifiers")
    if not 0 <= args.context_selector <= 0xFF:
        parser.error("--context-selector must be between 0 and 255")
    context_prefix = args.prefix.startswith(("05E8", "05E4"))
    if args.context_selector != 5 and not context_prefix:
        parser.error("--context-selector requires a context-selected control prefix")
    if args.pair_context and args.prefix not in ("05E803", "05E4FE"):
        parser.error("--pair-context requires --prefix 05E803 or 05E4FE")
    if args.second_context_selector != 89 and not (args.pair_context and args.prefix == "05E4FE"):
        parser.error("--second-context-selector requires --pair-context --prefix 05E4FE")
    if not 0 <= args.second_context_selector <= 0xFF:
        parser.error("--second-context-selector must be between 0 and 255")
    if args.translation_address is not None and (args.heart or args.explicit_break or
                                                  args.numeric_max or args.pair_context):
        parser.error("--translation-address cannot be combined with other fixture modifiers")
    translation_row = None
    if args.translation_address is not None:
        translation_row = next((row for row in insert.load_translations()
                                if row[2] == args.translation_address), None)
        if translation_row is None:
            parser.error(f"no translated row exists at {args.translation_address:#08X}")
    report_suffix = (("_explicit_break" if args.explicit_break else "") +
                     ("_numeric_max" if args.numeric_max else "") +
                     (f"_selector_{args.context_selector}" if context_prefix else "") +
                     (f"_second_{args.second_context_selector}"
                      if args.pair_context and args.prefix == "05E4FE" and args.second_context_selector != 89 else "") +
                     (f"_translation_{args.translation_address:06x}"
                      if args.translation_address is not None else "") +
                     (f"_from_{args.page_start}" if args.page_start or args.page_count else "") +
                     ("_completion" if args.completion_notice else "") +
                     ("_items" if args.item_notice else "") +
                     ("_name_end" if args.name_end else ""))
    if args.floor_notice:
        report_suffix += f"_floor_{args.floor_selector}"
    if args.prefix == "05C80003":
        report_suffix += f"_personality_{args.personality_selector}"
    if not ROM.is_file() or not STATE.is_file():
        raise FileNotFoundError("build the VWF ROM and control_prefix_entry.state first")
    OUT.mkdir(parents=True, exist_ok=True)
    harness.full_dispatch_routine()
    harness.live_flush_routine()
    harness.live_glyph_routine(harness.WORD_MEASURE_ADDR, harness.PAGE_DRAWN)
    harness.marker_check_routine()
    pair_e4 = args.pair_context and args.prefix == "05E4FE"
    control_code = ("{05E4FE}+{05E4FC}" if pair_e4 else "{05E803} {05E806}") if args.pair_context else "{" + args.prefix + "}"
    if args.prefix == "05C80003":
        control_code = "{05C8" + f"{args.personality_selector:02X}" + "03}"
    if args.translation_address is not None:
        assert translation_row is not None
        fixture_pages = tuple(translation_row[4].split("|"))
        if fixture_pages and fixture_pages[-1] == "":
            fixture_pages = fixture_pages[:-1]
        fixture_pages = fixture_pages[args.page_start:
            args.page_start + args.page_count if args.page_count else None]
        if not fixture_pages:
            parser.error("selected translation page range is empty")
    else:
        fixture_pages = (("SO, HERE {27}!", "I AM GLAD YOU ARE HERE.", STATIC_PAGES[2])
                     if args.heart else
                     (STATIC_PAGES[0], "FAILED THE{01}TRIAL...", STATIC_PAGES[2])
                     if args.explicit_break else STATIC_PAGES)
    if args.pair_context:
        fixture_pages = ("OK.", STATIC_PAGES[1], STATIC_PAGES[2])
    if args.name_end:
        fixture_pages = ("{05DA}+{05DA}={05D9}", STATIC_PAGES[1], "{05DA}")
    expected_pages = (("B " + fixture_pages[0], *fixture_pages[1:])
                      if args.prefix == "04D9" else STATIC_PAGES)
    if args.heart:
        expected_pages = fixture_pages
    elif args.prefix != "04D9":
        expected_pages = fixture_pages
    if args.pair_context:
        expected_pages = fixture_pages
    if args.name_end:
        expected_pages = ("SWD+SWD=TRAINEE", STATIC_PAGES[1], "SWD")
    if args.translation_address is not None:
        meta = json.loads((OUT / "font.json").read_text(encoding="utf-8"))
        width_blob = (OUT / "widths.bin").read_bytes()
        widths = {char: width_blob[i] for i, char in enumerate(meta["charset"])}
        labels = harness.dynamic_label_strings(ROM.read_bytes(), harness.glyph_for_encoded_code(), widths)
        def expand(match):
            if match[1].startswith("03"):
                return ""  # dialogue-state parameter, no glyphs
            if match[1] in ("04D8", "04D9", "04DA"):
                return {"04D8": "AZZ", "04D9": "B", "04DA": "G"}[match[1]]
            if "{04E803}" in translation_row[4]:
                if match[1] == "04E803":
                    return "TEST"
                if match[1] == "05E806":
                    return "FIGHTR"
            token = int(match[1], 16)
            if token in labels:
                return labels[token][0]
            return match[0]
        expected_pages = tuple(re.sub(r"\{([0-9A-Fa-f]+)\}", expand, page)
                               for page in expected_pages)
    notice_source = 0x0847D7 if args.item_notice else 0x07690F
    if args.floor_notice:
        from dialogue_stream import tokens
        notice_source = 0x06449D
        production = ROM.read_bytes()
        end = list(tokens(production, notice_source))[-1][0]
        raw = production[notice_source:end + 1]
        raw = raw[:2] + bytes((args.floor_selector,)) + raw[3:]
        control_code = "{" + raw[:4].hex() + "}"
        # Remove the terminal zero; make_test_rom supplies its own final break.
        fixture_pages = ("{" + raw[4:-1].hex() + "}",)
        sys.path.insert(0, str(ROOT / "script"))
        from dungeon_items import ITEMS
        expected_pages = (ITEMS[args.floor_selector][1] + " GOT IT.", "HEAR FLOOR ITEM HELP?")
    if args.item_notice:
        from dialogue_stream import tokens
        production = ROM.read_bytes()
        end = list(tokens(production, notice_source))[-1][0]
        raw = production[notice_source:end + 1]
        fixture_pages = ("{" + raw[4:-2].hex() + "}",)
        expected_pages = ("FRAMED PRINT GOT ONE.", "STUBBORN BADGE GOT ONE.", "WIS BROOCH E GOT IT.")
    if args.completion_notice:
        # Read the actual built record across the legacy false terminator.
        raw = ROM.read_bytes()[0x07690F:0x076927]
        if not raw.startswith(b"\x03\xd9") or not raw.endswith(b"\x02\0"):
            raise RuntimeError("unexpected completion notice boundary")
        fixture_pages = ("{" + raw[2:-2].hex() + "}", *STATIC_PAGES[1:])
        expected_pages = ("FIGHTR DONE!{01} 12345 GALD.", *STATIC_PAGES[1:])
    test_rom = make_test_rom(control_code, fixture_pages, args.explicit_break,
                             args.item_notice or args.floor_notice)
    if args.completion_notice or args.item_notice or args.floor_notice:
        # Use production marker decisions for this record, rather than the
        # fixture writer's permissive marks (which also mark operands).
        production = ROM.read_bytes()
        fixture = bytearray(test_rom.read_bytes())
        for offset in range(len(raw) - 1):
            source = notice_source + offset
            target = ANCHOR + offset
            flag = (production[harness.MARKER_BASE + (source >> 3)] >> (source & 7)) & 1
            at = harness.MARKER_BASE + (target >> 3)
            fixture[at] = (fixture[at] & ~(1 << (target & 7))) | (flag << (target & 7))
        harness.checksum(fixture)
        test_rom.write_bytes(fixture)
    pb = nd.new_emulator(test_rom)
    snapshots = []
    active_codes = []
    dispatch_trace = []
    flush_active = False
    waiting_for_final_tile = False
    border_before = None
    f0_before = None

    def border_cells():
        cells = ([(r, c) for r in (13, 17) for c in range(20)] +
                 [(r, c) for r in (14, 16) for c in (0, 1, 18, 19)])
        return tuple(pb.memory[0x9800 + row * 32 + col] for row, col in cells)

    def glyph_hook(_):
        if pb.memory[harness.PAGE_ACTIVE] == 0x5A:
            active_codes.append(int(pb.register_file.B))

    def trace_dispatch(label):
        dispatch_trace.append({
            "label": label,
            "pc": pb.register_file.PC,
            "a": pb.register_file.A,
            "bc": (pb.register_file.B << 8) | pb.register_file.C,
            "de": (pb.register_file.D << 8) | pb.register_file.E,
            "hl": pb.register_file.HL,
            "source_bank": pb.memory[0xC706],
            "source": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
            "rom_bank": pb.memory[0x2100],
            "active": pb.memory[harness.PAGE_ACTIVE],
            "checked": pb.memory[harness.PAGE_CHECKED],
            "name_control": pb.memory[harness.PAGE_NAME_CONTROL],
            "name_seen": pb.memory[harness.PAGE_NAME_SEEN],
            "dynamic_count": pb.memory[0xC717],
            "pen": pb.memory[harness.PEN],
            "line": pb.memory[harness.LINE],
        })

    def queue_hook(_):
        nonlocal flush_active, border_before, f0_before
        flush_active = True
        if border_before is None:
            border_before = border_cells()
            f0_before = bytes(pb.memory[0x8F00:0x8F10])

    def executor(_):
        nonlocal waiting_for_final_tile
        if flush_active:
            hl = pb.register_file.HL
            source = pb.memory[hl + 2] | (pb.memory[hl + 3] << 8)
            if source == harness.LINE_TILES + 0x1E0:
                waiting_for_final_tile = True

    def copy_done(_):
        nonlocal flush_active, waiting_for_final_tile
        if not waiting_for_final_tile:
            return
        snapshots.append({
            "codes": active_codes[:],
            "top": [bytes(pb.memory[0x8E00 + i * 16:0x8E10 + i * 16]) for i in range(16)],
            "bottom": [bytes(pb.memory[0x8F10 + i * 16:0x8F20 + i * 16]) for i in range(15)],
            "row14": [pb.memory[0x9800 + 14 * 32 + c] for c in range(20)],
            "row16": [pb.memory[0x9800 + 16 * 32 + c] for c in range(20)],
            "border": border_cells(),
            "tile_f0": bytes(pb.memory[0x8F00:0x8F10]),
        })
        active_codes.clear()
        flush_active = False
        waiting_for_final_tile = False

    pb.hook_register(5, 0x40BB, glyph_hook, None)
    if context_prefix:
        for label in ("control_dynamic", "control_name_original", "control_name_resume",
                      "wrap_name_pending", "wrap_name_dynamic", "wrap_name_suffix",
                      "wrap_marker_lookup", "wrap_marker_done", "wrap_unmarked"):
            if label in harness.DISPATCH_LABELS:
                pb.hook_register(5, harness.DISPATCH_ADDR + harness.DISPATCH_LABELS[label],
                                 lambda _, name=label: trace_dispatch(name), None)
        pb.hook_register(0, 0x1316, lambda _: trace_dispatch("bank0_1316_table_call"), None)
        pb.hook_register(9, 0x532F, lambda _: trace_dispatch("bank9_532f_table_lookup"), None)
    pb.hook_register(0x80, harness.FLUSH_ADDR + harness.FLUSH_LABELS["queue"], queue_hook, None)
    pb.hook_register(0x00, 0x15F8, executor, None)
    pb.hook_register(0x01, 0x4D10, copy_done, None)
    try:
        with STATE.open("rb") as state_file:
            pb.load_state(state_file)
        if translation_row is not None:
            pb.memory[0xC982:0xC986] = b"AZZ\0"
            pb.memory[0xC9BC:0xC9BE] = b"B\0"
            pb.memory[0xCA18:0xCA1A] = b"G\0"
        if translation_row is not None and "{04E803}" in translation_row[4]:
            pb.memory[0xCAE6:0xCAE9] = bytes((7, 0, 0))
            pb.memory[0xCAE9:0xCAEC] = bytes((5, 0, 0))
            pb.memory[0xC9A0:0xC9A5] = b"TEST\0"
        if args.prefix.startswith("04C0"):
            selector = int(args.prefix[-2:], 16)
            image = ROM.read_bytes()
            at = 0x8001 + selector * 2
            destination = int.from_bytes(image[at:at + 2], "little")
            pb.memory[destination:destination + 5] = b"TEST\0"
        if args.prefix == "04E8FD":
            pb.memory[0xCBE0:0xCBE3] = bytes((7, 0, 0))
            pb.memory[0xC9A0:0xC9A5] = b"TEST\0"
        if args.prefix == "06E800":
            pb.memory[0xCAE3:0xCAE6] = bytes((0x39, 0x30, 0))  # 12345
        if args.completion_notice:
            pb.memory[0xCAE3:0xCAE6] = bytes((0x39, 0x30, 0))
            pb.memory[0xCAEC:0xCAEF] = bytes((5, 0, 0))  # FIGHTR
        if args.numeric_max:
            # 13CD resolves 06E806 to CAE3 + 06 and consumes a signed 24-bit value.
            pb.memory[0xCAE9] = 0xFF
            pb.memory[0xCAEA] = 0xFF
            pb.memory[0xCAEB] = 0x7F
        if context_prefix:
            # 13CD resolves E8 xx to a three-byte record at CAE3 + xx.
            selector_record = 0xCAE3 + int(args.prefix[4:6], 16)
            record_width = 2 if args.prefix.startswith("05E4") else 3
            pb.memory[selector_record:selector_record + record_width] = bytes((args.context_selector,)) + bytes(record_width - 1)
            if args.pair_context:
                second_record = 0xCAE3 + (0xFC if pair_e4 else 0x06)
                pb.memory[second_record:second_record + record_width] = bytes((args.second_context_selector,)) + bytes(record_width - 1)
        start_ptr = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
        if (pb.register_file.PC != 0x408D or pb.register_file.A != 0x04 or
                pb.memory[0xC706] != ANCHOR // 0x4000 or
                start_ptr != 0x4000 + ANCHOR % 0x4000):
            raise RuntimeError("saved state no longer begins at the expected name-control dispatcher")
        if args.prefix == "03D9":
            # Reuse the dispatch state and cursor; exercise the actual 0x03
            # control handler by selecting its control ID at the dispatcher.
            pb.register_file.A = 0x03
        elif args.prefix.startswith("06E8"):
            pb.register_file.A = 0x06
        elif context_prefix:
            pb.register_file.A = 0x05
        elif args.prefix.startswith(("05C0", "05C8", "05DA", "05D9")):
            pb.register_file.A = 0x05

        advances = 0
        for _ in range(1800):
            pb.tick(1, False)
            if len(snapshots) >= len(expected_pages):
                break
            if pb.memory[0xFFD4] == 8 and len(snapshots) > advances:
                advances = len(snapshots)
                pb.tick(1, True)
                page_tag = "heart" if args.heart else args.prefix.lower()
                pb.screen.image.save(OUT / f"vwf_wrapped_{page_tag}{report_suffix}_page_{advances}.png")
                if advances < len(expected_pages):
                    pb.button_press("a")
                    pb.tick(1, False)
                    pb.button_release("a")
        pb.tick(1, True)
        final_tag = "heart" if args.heart else args.prefix.lower()
        pb.screen.image.save(OUT / f"vwf_wrapped_{final_tag}{report_suffix}_final.png")

        code_to_glyph = {code: char for code, char in harness.glyph_for_encoded_code().items()}
        context_label = None
        second_context_label = None
        if context_prefix:
            meta = json.loads((OUT / "font.json").read_text(encoding="utf-8"))
            width_bytes = (OUT / "widths.bin").read_bytes()
            context_widths = {char: width_bytes[i] for i, char in enumerate(meta["charset"])}
            labels = harness.dynamic_label_strings(ROM.read_bytes(),
                                                   harness.glyph_for_encoded_code(),
                                                   context_widths)
            resolved = labels.get(0x05C000 | args.context_selector)
            if resolved is None:
                raise RuntimeError(f"selector {args.context_selector} has no translated supported string")
            context_label = resolved[0]
            if args.pair_context:
                resolved = labels.get(0x05C000 | args.second_context_selector)
                if resolved is None:
                    raise RuntimeError(f"selector {args.second_context_selector} has no translated supported string")
                second_context_label = resolved[0]
        summaries = []
        for i, snap in enumerate(snapshots):
            expected_text = expected_pages[i] if i < len(expected_pages) else None
            dynamic_decode_error = None
            if (args.prefix.startswith("04C0") or args.prefix == "04E8FD") and i == 0:
                expected_text = "TEST " + expected_pages[i]
            elif args.prefix in ("05D9", "05DA") and i == 0:
                expected_text = ("TRAINEE " if args.prefix == "05D9" else "SWD ") + expected_pages[i]
            elif args.prefix == "05C000" and i == 0:
                expected_text = "DUMMY " + expected_pages[i]
            elif args.prefix == "05C80003" and i == 0:
                sys.path.insert(0, str(ROOT / "script"))
                from personality_labels import LABELS
                expected_text = LABELS[args.personality_selector][1] + " " + expected_pages[i]
            elif args.prefix == "05C80004" and i == 0 and not args.floor_notice:
                expected_text = "COPPER MATTOCK " + expected_pages[i]
            elif args.prefix == "05C89400" and i == 0:
                expected_text = "SPD SCARF C " + expected_pages[i]
            elif args.prefix == "06E800" and i == 0:
                expected_text = "12345 " + expected_pages[i]
            elif args.numeric_max and args.prefix == "06E806" and i == 0:
                # The numeric control expands through the stock formatter before the
                # VWF glyph hook, so its digits are absent from active_codes.
                expected_text = "8388607 " + expected_pages[i]
            elif args.pair_context and i == 0:
                expected_text = context_label + ("+" if pair_e4 else " ") + second_context_label + " " + fixture_pages[0]
            elif context_prefix and i == 0:
                expected_text = context_label + " " + fixture_pages[0]
            elif ((args.heart or args.prefix.startswith("05C0") or args.prefix == "06E806")
                    and i == 0):
                try:
                    expected_text = "".join(code_to_glyph[code] for code in snap["codes"])
                except KeyError as exc:
                    expected_text = None
                    dynamic_decode_error = int(exc.args[0])
                else:
                    dynamic_decode_error = None
            expected = harness.golden_tiles(expected_text) if expected_text is not None else []
            actual = snap["top"] + snap["bottom"]
            # The game reserves the shared F0 frame tile, so only 15 second-line
            # tiles are uploaded; the golden model emits 16 for that line.
            expected = expected[:31]
            mismatches = [j for j, (a, b) in enumerate(zip(actual, expected)) if a != b]
            summaries.append({
                "page": i + 1,
                "rendered_codes": snap["codes"],
                "expected_text": expected_text,
                "dynamic_decode_error": dynamic_decode_error if (args.heart or args.prefix.startswith("05C0") or args.prefix == "06E806") and i == 0 else None,
                "tiles_match_golden": actual == expected,
                "tile_mismatches": mismatches,
                "tile_mismatch_details": [
                    {"tile": j, "actual": actual[j].hex(), "expected": expected[j].hex()}
                    for j in mismatches[:6]
                ],
                "actual_sha1": hashlib.sha1(b"".join(actual)).hexdigest(),
                "expected_sha1": hashlib.sha1(b"".join(expected)).hexdigest(),
                "actual_first_tile": actual[0].hex() if actual else None,
                "expected_first_tile": expected[0].hex() if expected else None,
                "map_top_matches": snap["row14"][2:18] == list(range(0xE0, 0xF0)),
                "map_bottom_matches": snap["row16"][2:17] == list(range(0xF1, 0x100)),
                "border_unchanged": snap["border"] == border_before,
                "tile_f0_unchanged": snap["tile_f0"] == f0_before,
            })
        report = {
            "rom_sha1": hashlib.sha1(test_rom.read_bytes()).hexdigest(),
            "starting_source": f"{ANCHOR:06X}",
            "control_prefix": "heart-symbol" if args.heart else control_code,
            "numeric_source": "0xCAE9=FF FF 7F" if args.numeric_max else None,
            "context_selector": args.context_selector if context_prefix else None,
            "pages_expected": len(expected_pages),
            "pages_uploaded": len(snapshots),
            "first_page_reflow_lines": harness.wrapped_lines(text=expected_pages[0]),
            "pages": summaries,
            "dispatch_trace": dispatch_trace,
            "no_crash": 0 < pb.register_file.PC < 0xFE00 and pb.register_file.SP != 0,
        }
        report_tag = "heart" if args.heart else "pair_context_e4" if pair_e4 else "pair_context" if args.pair_context else args.prefix.lower()
        report_path = OUT / f"vwf_wrapped_pages_{report_tag}{report_suffix}_test.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return int(not (len(snapshots) == len(expected_pages) and report["no_crash"] and
                        len(summaries) == len(expected_pages) and
                        all(p["tiles_match_golden"] and p["map_top_matches"] and
                            p["map_bottom_matches"] and p["border_unchanged"] and
                            p["tile_f0_unchanged"] for p in summaries)))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
