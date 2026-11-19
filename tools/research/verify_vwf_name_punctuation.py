"""Verify punctuation input and its later VWF rendering through the live name keyboard.

Run ``tools/research/progress_vwf_name.py`` first to create the PyBoy keyboard
checkpoint, then run this verifier against the current VWF build.
"""
from __future__ import annotations

import hashlib
import json
import sys
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]

import nd  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402
from progress_vwf_name import (  # noqa: E402
    dialogue_text_present,
    name_buffer,
    wait_frames,
    wait_dialogue_boundary,
)

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
STATE = ROOT / "work" / "vwf" / "name_keyboard.state"
OUT = ROOT / "work" / "vwf"
PUNCTUATION_KEYS = (
    (",", 2, 7, 0x2E), (".", 2, 8, 0xA1), ("!", 2, 9, 0x21),
    ("?", 3, 5, 0x3F), ("-", 3, 6, 0x2D), (":", 3, 7, 0x3A),
    ("/", 3, 8, 0x2F), ("(", 3, 9, 0x28), (")", 4, 5, 0x29),
    (" ", 4, 9, 0x20),
)


def name_key_path(down: int, right: int) -> None:
    """Move from the initialized name field to a measured keyboard cell."""
    for button in ("right", "down", *("down" for _ in range(down)),
                   *("right" for _ in range(right))):
        nd.press(PB, button, hold=6, wait=6)


def name_key_read(_context) -> None:
    registers = PB.register_file
    NAME_KEY_READS.append({
        "code": int(PB.memory[registers.HL]),
        "pointer": f"{registers.HL:04X}",
    })


def glyph_read(_context) -> None:
    bank = int(PB.memory[0xC706])
    pointer = PB.memory[0xC707] | PB.memory[0xC708] << 8
    old_svbk = PB.memory[0xFF70] & 7
    PB.memory[0xFF70] = harness.VWF_WRAM_BANK
    active = PB.memory[harness.PAGE_ACTIVE]
    PB.memory[0xFF70] = old_svbk or 1
    NAME_GLYPHS.append({"code": int(PB.register_file.B), "bank": bank,
                        "pointer": f"{pointer:04X}", "active": int(active)})


def frame_cells() -> tuple[int, ...]:
    tilemap = PB.tilemap_background
    positions = ([(row, col) for row in (13, 17) for col in range(20)] +
                 [(row, col) for row in (14, 16) for col in (0, 1, 18, 19)])
    return tuple(tilemap.tile_identifier(col, row) for row, col in positions)


def main() -> int:
    global PB, NAME_KEY_READS, NAME_GLYPHS
    if not ROM.is_file() or not STATE.is_file():
        raise FileNotFoundError("build VWF and run progress_vwf_name.py first")
    rom_hash = hashlib.sha1(ROM.read_bytes()).hexdigest()
    PB = nd.new_emulator(ROM)
    PB.set_emulation_speed(0)
    with STATE.open("rb") as source:
        keyboard_state = source.read()
    PB.hook_register(8, 0x73B2, name_key_read, None)
    PB.hook_register(5, 0x40BB, glyph_read, None)

    key_results = []
    for char, down, right, expected in PUNCTUATION_KEYS:
        PB.load_state(BytesIO(keyboard_state))
        NAME_KEY_READS = []
        wait_frames(PB, 120)
        name_key_path(down, right)
        nd.press(PB, "a", hold=6, wait=12)
        actual = name_buffer(PB)
        key_results.append({
            "character": char,
            "expected_code": expected,
            "read": NAME_KEY_READS[-1] if NAME_KEY_READS else None,
            "buffer": actual.hex(),
            "passed": bool(NAME_KEY_READS and NAME_KEY_READS[-1]["code"] == expected and
                           actual == b"MEL" + bytes((expected,))),
        })

    # The game's full-stop code is 0xA1 rather than ASCII 0x2E. Enter it and
    # follow the actual child-name insertion so the test covers the VWF path.
    PB.load_state(BytesIO(keyboard_state))
    NAME_KEY_READS = []
    NAME_GLYPHS = []
    wait_frames(PB, 120)
    name_key_path(2, 8)
    nd.press(PB, "a", hold=6, wait=12)
    input_buffer = name_buffer(PB)
    NAME_GLYPHS.clear()
    for _ in range(2):
        nd.press(PB, "a")
        nd.settle(PB)
    boundary = wait_dialogue_boundary(PB, timeout=2400)
    wait_frames(PB, 120)
    PB.screen.image.save(OUT / "name_punctuation_period_dialogue.png")
    border = frame_cells()
    vwf_codes = [glyph["code"] for glyph in NAME_GLYPHS if glyph["active"] == 0x5A]
    vwf_text = "".join("." if code == 0xA1 else chr(code)
                       for code in vwf_codes if 0x20 <= code <= 0x7E or code == 0xA1)
    passed = (all(row["passed"] for row in key_results) and input_buffer == b"MEL\xA1" and
              boundary == "page" and dialogue_text_present(PB) and 0xA1 in vwf_codes and
              all(glyph["active"] == 0x5A for glyph in NAME_GLYPHS) and
              0 < PB.register_file.PC < 0xFE00 and PB.register_file.SP != 0)
    report = {
        "rom_sha1": rom_hash,
        "keyboard_inputs": key_results,
        "keyboard_inputs_pass": all(row["passed"] for row in key_results),
        "period_name_buffer": input_buffer.hex(),
        "name_use_vwf_text": vwf_text,
        "period_emitted_through_vwf": 0xA1 in vwf_codes,
        "name_use_boundary": boundary,
        "dialogue_has_visible_ink": dialogue_text_present(PB),
        "border_cells": border,
        "no_crash": 0 < PB.register_file.PC < 0xFE00 and PB.register_file.SP != 0,
        "passed": passed,
    }
    (OUT / "name_punctuation_runtime.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8")
    PB.stop(save=False)
    print(json.dumps({key: value for key, value in report.items()
                      if key != "border_cells"}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    NAME_KEY_READS: list[dict[str, object]] = []
    NAME_GLYPHS: list[dict[str, object]] = []
    PB = None
    raise SystemExit(main())
