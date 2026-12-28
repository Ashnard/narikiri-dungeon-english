"""Build a Japanese-ROM fixed-string VWF ROM harness for emulator verification.

This Japanese-ROM harness assembles a runtime per-glyph blitter. It reads character codes, glyph
bitmaps and advances from bank 0x80, wraps at 128 pixels, expands the line buffers to 2bpp tiles,
and lets the game's own queue and VBlank executor upload them.

    python -X utf8 tools/vwf_rom_harness.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
import re
from pathlib import Path

import dialogue_case
import insert as text_insert
import make_font_vwf as font
from dialogue_stream import token_width

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
OUT = ROOT / "work" / "vwf"
OUTPUT = OUT / "rom_vwf_live.gbc"
# Reflow the translated five-page prologue from script/manual.txt into three pages.
# Each page has ordinary text only; the renderer must wrap words at pixel widths.
TEXT_PAGES = (
    "A CHILD HOLDS GREAT PROMISE. CHILDREN LEARN FROM PARENTS.",
    "ALL ARE BORN WITH PURE HEARTS.",
    "HERE ARE TWO BABIES. GIRL AND BOY TWINS.",
)
TEXT = TEXT_PAGES[0]
FONT_BANK = 0x80
EXPANDED_DIALOGUE_BANK = 0x91
EXTRA_DIALOGUE_BANK = 0x93  # 0x92 contains the redirect helper and table
DIALOGUE_BANK_END = 0xA0  # exclusive, keep the marker test constant size
LATE_DIALOGUE_BANKS = range(0xB0, 0xC0)     # A0 and up hold the menus
DIALOGUE_BANKS = (EXPANDED_DIALOGUE_BANK, *range(EXTRA_DIALOGUE_BANK, DIALOGUE_BANK_END), *LATE_DIALOGUE_BANKS)
ROUTINE_ADDR = 0x4000
FLUSH_ADDR = 0x4400
TEXT_ADDR = 0x5300
LOOKUP_ADDR = 0x5400
WIDTH_ADDR = 0x5500
FONT_ADDR = 0x5A00
STREAM_WRAM = 0xC74A
DISPATCH_ADDR = 0x7AF5
SOURCE_TEXT_ADDR = 0x0A1B0B
MARKER_CHECK_ADDR = 0x4800
MARKER_READ_ADDR = 0x1F23
WORD_MEASURE_ADDR = 0x0091
FULL_WIDTH_ASCII_ADDR = 0x5800
KANA_CODES = range(0x60, 0x7B)      # a-z and the apostrophe in the script, kana in the names of a Japanese save
KANA_INDEX = 0x100 - 0x20           # where those kana start in the lookup and width tables
STANDARD_TILE_IDS_ADDR = 0x5900
VWF_WRAM_BANK = 2
COPY_WRAPPER_ADDR = 0x7A00
COPY_CALL_SITE = 0x4D0A
RAM_INIT_ADDR = 0x7A50              # bank 1; tools/build_qol.py puts a cave at 7A28-7A3F
RAM_INIT_CALL_SITE = 0x4044         # CALL 0650: the boot code fills C000-DFFF with AA
# The original Game Boy has no WRAM banks: "bank 2" is the game's own RAM there. Everything the renderer keeps must
# therefore stay inside DA00-DE7F, which the game never uses in either mode (docs/re/vwf.md, "Renderer RAM").
LINE_BITMAP = 0xDA00                # two 16x8-byte line bitmaps, page aligned
LINE_TILES = 0xDB00                 # DB00-DCFF: the same lines as 32 tiles
RENDERER_VARS = 0xDDE0              # DDE0-DDFF: all the variables below, cleared at boot
RENDERER_VARS_SIZE = 0x20
PAGE_ACTIVE = 0xDDFC
PAGE_CHECKED = 0xDDFD
MARKER_SOURCE_BANK = 0xDDFB
PAGE_DRAWN = 0xDDFA
PAGE_BITMAP = PAGE_DRAWN
PAGE_NAME_CONTROL = 0xDDFE
PAGE_NAME_SEEN = 0xDDF7
PAGE_NAME_LINE = 0xDDF8
PAGE_NAME_PEN = 0xDDFF
MARKER_BASE = 0x204000
MARKER_SIZE = 0x40000
MAX_INPUT_NAME_CHARS = 4
NAME_INSERT_CONTROLS = {0x04D9, 0x04DA, 0x04DB}
# 04D8 inserts the player's own 1..8 character name in the village tutorial.
PLAYER_NAME_INSERT_CONTROLS = {0x04D8}
MAX_PLAYER_NAME_CHARS = 8
# 04 C0 xx selects a named WRAM buffer through the bank-2 table at 4001.
# C0 requires its selector byte; treating 04C0 as a complete token consumes
# the next English character as an index. Keep all observed selectors explicit.
# Runtime tracing on the village explanation at 09C307 measured the longest
# live value used by the English route (NARIHSE, seven glyphs). Keep this
# separate from keyboard-entered child names, whose limit is four.
ROM_NAME_INSERT_CONTROLS = {0x04C004, 0x04C005, 0x04C006, 0x04C007, 0x04C009, 0x04E8FD, 0x04E803}
ALL_NAME_INSERT_CONTROLS = (NAME_INSERT_CONTROLS | PLAYER_NAME_INSERT_CONTROLS |
                            ROM_NAME_INSERT_CONTROLS)
MAX_ROM_NAME_CHARS = 7


def name_control_at(data, offset):
    if data[offset] != 4 or offset + 1 >= len(data):
        return None
    width = token_width(data, offset)
    if offset + width > len(data):
        return None
    token = int.from_bytes(data[offset:offset + width], "big")
    return (token, width) if token in ALL_NAME_INSERT_CONTROLS else None


def without_bank_id(english):
    if english.startswith("{"):
        close = english.index("}")
        raw = text_insert.encode(english[:close + 1])[1:]
        return ("{" + raw.hex() + "}" if raw else "") + english[close + 1:]
    return english[1:]

ZERO_WIDTH_ESCAPED_CONTROLS = {0x05C6CA}
ZERO_WIDTH_ESCAPED_GLYPHS = {0xC6, 0xCA}
# These observed 0x06E8/0x06E4 forms use the game's signed 32-bit decimal
# formatter (0x1386) and insert its result from the C6EC WRAM scratch buffer.
# Reserve the longest signed 32-bit decimal representation, including '-'.
NUMERIC_INSERT_CONTROLS = {0x06E800, 0x06E806, 0x06E803, 0x06E8FD,
                           0x06E429, 0x06E42B, 0x06E42D}
MAX_DYNAMIC_NUMBER_CHARS = 11
# 05C0xx dispatches through the English ROM's bank-9 name/label pointer table.
DYNAMIC_LABEL_TABLES = {0xC0: 0x25354}
DYNAMIC_LABEL_BANK = 9
# 05 E8 FD resolves a three-byte WRAM record to a selector in the same
# bank-9 pointer table. Its value is context-dependent (class, item, etc.),
# but valid selectors use translated strings measured from that table.
CONTEXT_DYNAMIC_CONTROLS = {0x05E803, 0x05E806, 0x05E809, 0x05E83A, 0x05E8FD,
                            0x05E4FE, 0x05E4FC}
# The house-introduction script uses 05 A1, followed by the page-separator
# byte 02, to splice this fixed display name. The game consumes that 02 as
# the control parameter, so the translated page parser sees a two-byte token.
DYNAMIC_FIXED_CONTROLS = {0x05A1: 0x00E653, 0x05D9: 0x025556, 0x05DA: 0x02555F}
DYNAMIC_FIXED_SUFFIXES = {0x05A1: "."}
# Renderer buffers and state live in CGB WRAM bank 2, which is unused by the
# scene's bank-1 camera/map state. These name-intro rows therefore use the same
# VWF layout and map writer as the rest of dialogue.
VWF_NATIVE_LAYOUT_ROWS: set[int] = set()
# Personality descriptions on the status page: two rows of 16 codes, so the spaces between them must stay.
VWF_FIXED_UI_ROWS = set(range(0x147D7, 0x14DBA))
# The Secret Memo draws each title and line separately in fixed cells.
# E863 is a partial extraction inside the first title at E861.
VWF_FIXED_UI_ROWS.update(range(0xE861, 0xE978))
VWF_FIXED_UI_ROWS.update(range(0xEB58, 0xF924))
VWF_FIXED_UI_ROWS.update(range(0xF931, 0xFA35))  # Tactics names and fixed help.
VWF_FIXED_UI_ROWS.add(0x13DF91)  # Three command rows with fixed battle cursor columns.
VWF_NATIVE_PAGE_STARTS: set[int] = set()
# These overlapping memory-stone strings have direct interior pointers at
# 0x09C3E9 and 0x09C404. Keep the encoded byte offsets stable so every pointer
# lands on the beginning of its translated page, including the consumed space
# after each 0x02 page control.
VWF_PRESERVE_LAYOUT_ROWS = {0x09C3D9, 0x09C3E9, 0x09C404}
PEN = 0xDDE0
LINE = 0xDDE1
WIDTH = 0xDDE2
ROW_COUNT = 0xDDE3
GLYPH_ROW = 0xDDE4
SHIFTED = 0xDDE5
CHAR_CODE = 0xDDE6
GLYPH_ID = 0xDDE7
WORD_WIDTH = 0xDDE8
NAME_END = 0xDDE9
ASM_LABELS: dict[str, int] = {}
FLUSH_LABELS: dict[str, int] = {}
DISPATCH_LABELS: dict[str, int] = {}
MARKER_LABELS: dict[str, int] = {}
NAME_ENTRY_PATCH_COUNT = 0


class Asm:
    """Small label/fixup assembler for the SM83 instructions used by this routine."""

    def __init__(self, origin: int = ROUTINE_ADDR):
        self.code = bytearray()
        self.labels: dict[str, int] = {}
        self.fixups: list[tuple[int, str, str]] = []
        self.origin = origin

    def emit(self, *values: int) -> None:
        self.code.extend(values)

    def select_wram(self, bank: int) -> None:
        """Select CGB switchable WRAM bank without changing CPU flags."""
        self.emit(0x3E, bank, 0xE0, 0x70)

    def select_wram_preserving_af(self, bank: int) -> None:
        """Select a WRAM bank while preserving the caller's accumulator and flags."""
        self.emit(0xF5)
        self.select_wram(bank)
        self.emit(0xF1)

    def label(self, name: str) -> None:
        self.labels[name] = len(self.code)

    def jr(self, op: int, name: str) -> None:
        self.emit(op, 0)
        self.fixups.append((len(self.code) - 1, "rel", name))

    def abs(self, op: int, name: str) -> None:
        self.emit(op, 0, 0)
        self.fixups.append((len(self.code) - 2, "abs", name))

    def resolve(self) -> bytes:
        for pos, kind, name in self.fixups:
            target = self.labels[name]
            if kind == "rel":
                rel = target - (pos + 1)
                if not -128 <= rel <= 127:
                    raise ValueError(f"JR to {name} is out of range ({rel})")
                self.code[pos] = rel & 0xFF
            else:
                addr = self.origin + target
                self.code[pos:pos + 2] = addr.to_bytes(2, "little")
        return bytes(self.code)


def emit_atomic_far_call(a: Asm, address: int, bank: int = 0x80) -> None:
    """Keep interrupts masked until the far-call trampoline restores the caller bank."""
    a.emit(0xF3, 0xCD, 0xF7, 0x04, address & 0xFF, address >> 8, bank, 0xFB)


def emit_far_call(a: Asm, address: int, bank: int = 0x80) -> None:
    """Far call for a caller that already ran DI; returns with interrupts still masked.

    The caller must restore SVBK to the game's bank (1) and only then run EI, so a pending VBlank
    cannot enter the VBlank sound driver with the renderer's WRAM bank 2 mapped.
    """
    a.emit(0xCD, 0xF7, 0x04, address & 0xFF, address >> 8, bank)


def checksum(rom: bytearray) -> None:
    x = 0
    for i in range(0x134, 0x14D):
        x = (x - rom[i] - 1) & 0xFF
    rom[0x14D] = x
    total = sum(rom[:0x14E]) + sum(rom[0x150:])
    rom[0x14E:0x150] = (total & 0xFFFF).to_bytes(2, "big")


def glyph_for_encoded_code() -> dict[int, str]:
    """Map game text bytes to intended glyphs, including raw punctuation from the name keyboard."""
    glyph_for_code = {code: char for char, code in text_insert.DIALOGUE.items()}
    for char in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 !?-/():,":
        code = ord(char)
        prior = glyph_for_code.get(code)
        if prior is not None and prior != char:
            raise SystemExit(f"conflicting VWF character code {code:02X}: {prior!r} / {char!r}")
        glyph_for_code[code] = char
    # Japanese glyph code 0x27 is the heart icon. English dialogue retains it
    # in a few localized lines, so give the VWF font a deliberate pixel glyph.
    glyph_for_code[0x27] = "♥"
    return glyph_for_code


def dynamic_label_strings(image: bytes | bytearray,
                          glyph_for_code: dict[int, str],
                          widths: dict[str, int]) -> dict[int, tuple[str, int]]:
    """Resolve supported dynamic insertions and their exact VWF advances."""
    table: dict[int, tuple[str, int]] = {}
    bank_start = DYNAMIC_LABEL_BANK * 0x4000
    bank_end = bank_start + 0x4000
    for control_class, pointer_table in DYNAMIC_LABEL_TABLES.items():
        for selector in range(0x100):
            pointer_at = pointer_table + selector * 2
            pointer = image[pointer_at] | image[pointer_at + 1] << 8
            if not 0x4000 <= pointer < 0x8000:
                continue
            source_at = bank_start + pointer - 0x4000
            terminator = image.find(b"\0", source_at, bank_end)
            if terminator <= source_at:
                continue
            raw = bytes(image[source_at:terminator])
            try:
                # Bank-9 text uses the game encoding: ASCII for Latin and
                # 0xA1 for the period glyph (among other possible symbols).
                text = "".join(glyph_for_code[code] for code in raw)
            except KeyError:
                continue
            if any(char not in widths for char in text):
                continue
            encoded_control = 0x050000 | (control_class << 8) | selector
            table[encoded_control] = (text, sum(widths[char] for char in text))
    for encoded_control, source_at in DYNAMIC_FIXED_CONTROLS.items():
        if source_at >= 0x25554:  # costume names 1 and 2: costume_names.py moves them, so follow the table.
            entry = 0x25354 + 2 * (encoded_control - 0x05D8)
            source_at = bank_start + int.from_bytes(image[entry:entry + 2], "little") - 0x4000
        terminator = image.find(b"\0", source_at)
        if terminator <= source_at:
            continue
        raw = bytes(image[source_at:terminator])
        try:
            text = "".join(glyph_for_code[code] for code in raw)
        except KeyError:
            continue
        text += DYNAMIC_FIXED_SUFFIXES.get(encoded_control, "")
        if all(char in widths for char in text):
            table[encoded_control] = (text, sum(widths[char] for char in text))
    # 05 C8 xx 04 resolves class 4 through bank 13's floor-item table.
    for selector in range(18):
        at = 0x145BF + selector * 2
        pointer = int.from_bytes(image[at:at + 2], "little")
        start = 0x10000 + pointer
        end = image.find(b"\0", start, 0x18000)
        try:
            text = "".join(glyph_for_code[code] for code in image[start:end])
        except KeyError:
            continue
        if text and all(char in widths for char in text):
            table[0x05C80003 | (selector << 8)] = (text, sum(widths[char] for char in text))
    for selector in range(58):
        at = 0x34B26 + selector * 2
        pointer = int.from_bytes(image[at:at + 2], "little")
        if not 0x4000 <= pointer < 0x8000:
            continue
        start = 0x30000 + pointer
        end = image.find(b"\0", start, 0x38000)
        try:
            text = "".join(glyph_for_code[code] for code in image[start:end])
        except KeyError:
            continue
        if text and all(char in widths for char in text):
            table[0x05C80004 | (selector << 8)] = (text, sum(widths[char] for char in text))
    return table


def context_dynamic_width(dynamic_strings: dict[int, tuple[str, int]] | None) -> int:
    """Reserve the widest translated bank-9 label for context-selected insertions."""
    if not dynamic_strings:
        return 0
    return max(width for token, (_text, width) in dynamic_strings.items()
               if token <= 0xFFFFFF)


def font_tables(face: str = font.DIALOGUE) -> tuple[bytes, bytes, bytes, bytes]:
    """The tables of one font: font.DIALOGUE or font.MENU (D61)."""
    cs = json.loads((OUT / "font.json").read_text(encoding="utf-8"))["charset"]
    table = {ch: font.glyphs(face)[ch][0] for ch in cs}
    widths = {ch: font.glyphs(face)[ch][1] for ch in cs}
    widths_blob = bytes(widths[ch] for ch in cs)
    glyph_ids = {ch: i for i, ch in enumerate(cs)}
    # The game text codec is not ASCII for punctuation: comma is encoded as 0x2E and
    # period as 0xA1. Build the runtime table from the game's verified encoder so the
    # translated script and the name keyboard resolve to the same intended glyphs.
    # The name keyboard writes raw ASCII for its extra symbols; the shared game
    # encodings for comma (0x2E) and period (0xA1) are inherited from insert.ENGLISH.
    glyph_for_code = glyph_for_encoded_code()
    missing = sorted(char for char in text_insert.DIALOGUE if char not in glyph_ids)
    if missing:
        raise SystemExit("VWF font is missing game text glyphs: " + ", ".join(repr(c) for c in missing))
    # The engine emits the Japanese selector glyphs associated with {05C6CA}.
    # They carry source grammar, not English ink. Map them to a transparent,
    # zero-advance glyph, and bound the full 0x20..0xFF lookup so high bytes
    # cannot index unrelated font data.
    hidden_glyph_id = len(cs)
    lookup_table = bytearray([0xFF] * (KANA_INDEX + len(KANA_CODES)))
    widths_ascii = bytearray(KANA_INDEX + len(KANA_CODES))
    for code in (*range(0x20, 0x7F), 0xA1):
        lookup_table[code - 0x20] = glyph_ids.get(glyph_for_code.get(code), 0xFF)
        widths_ascii[code - 0x20] = widths.get(glyph_for_code.get(code), 0)
    for code in ZERO_WIDTH_ESCAPED_GLYPHS:
        lookup_table[code - 0x20] = hidden_glyph_id
    widths_by_code = bytearray(widths_blob + b"\x00")
    glyphs = bytearray(b"".join(bytes(table[ch]) for ch in cs) + bytes(8))
    # Imported Japanese saves can carry kana party names into otherwise fully
    # translated dialogue. The stock sheet has one monochrome 8x8 tile for
    # every source code; its two bitplanes are identical. Fill only lookup
    # holes so the English keyboard and transparent grammar selectors retain
    # their existing meanings. Codes 0x60-0x7A are both kana (in those names)
    # and a-z (in the script), so their kana sit after the table proper; the
    # drawing code uses them when the text comes from RAM (D56).
    source = SOURCE.read_bytes()
    sheet = 0x2A * 0x4000 + 0x190B
    slots = [(code - 0x20, code) for code in range(0x20, 0x100)]
    slots += [(KANA_INDEX + i, code) for i, code in enumerate(KANA_CODES)]
    for slot, code in slots:
        if lookup_table[slot] != 0xFF:
            continue
        tile = source[sheet + code * 16:sheet + (code + 1) * 16]
        if len(tile) != 16 or any(tile[i] != tile[i + 1] for i in range(0, 16, 2)):
            raise SystemExit(f"source font tile {code:02X} is not monochrome")
        glyph_id = len(widths_by_code)
        if glyph_id >= 0xFF:
            raise SystemExit("Japanese name fallback exceeds the VWF glyph table")
        lookup_table[slot] = glyph_id
        widths_by_code.append(8)
        widths_ascii[slot] = 8
        glyphs.extend(tile[::2])
    if FONT_ADDR < STANDARD_TILE_IDS_ADDR + 0x20 or FONT_ADDR + len(glyphs) > 0x8000:
        raise SystemExit("VWF font overlaps another bank-0x80 region")
    return bytes(lookup_table), bytes(widths_by_code), bytes(widths_ascii), bytes(glyphs)


def page_fits_vwf(page: str, glyph_for_code: dict[int, str], widths: dict[str, int],
                  dynamic_strings: dict[int, tuple[str, int]] | None = None) -> bool:
    """Return whether a plain translated page (plus a max-length name token) fits the two-line dialogue box."""
    codes = text_insert.encode_dialogue(page)
    line_count, line_width, word_width = 1, 0, 0
    space_width = widths[" "]
    spaces = 0      # since the last word: the renderer draws every one of them, so `1: Yes  2: No` needs both
    # Reserve every insertion's maximum possible length, not only its value in
    # a particular save: child names are four characters, the player name is
    # eight, and the current ROM-backed display name is seven.
    numeric_width = MAX_DYNAMIC_NUMBER_CHARS * max(widths[ch] for ch in "0123456789-")

    i = 0
    while i < len(codes):
        code = codes[i]
        # 0x03 parameter controls (for example {03D9}) configure the native
        # dialogue state but do not occupy a glyph cell. Preserve the two raw
        # bytes in the stream while measuring only printable text.
        if code == 0x03 and i + 1 < len(codes):
            width = token_width(codes, i)
            if i + width > len(codes):
                return False
            i += width
            continue
        # Explicit stock line breaks (for example `FAILED THE{01}TRIAL...`)
        # are understood by the live glyph hook. Treat them as a hard line
        # boundary so short two-line messages can use VWF without changing
        # their authored layout.
        if code == 0x01:
            if word_width:
                if word_width > 128:
                    return False
                limit = 128 if line_count == 1 else 120
                trial = line_width + (spaces * space_width if line_width else 0) + word_width
                if trial > limit:
                    line_count += 1
                    line_width = word_width
                else:
                    line_width = trial
                word_width = 0
            line_count += 1
            if line_count > 2:
                return False
            line_width = spaces = 0
            i += 1
            continue
        if (code == 0x05 and i + 2 < len(codes) and
                (code << 16 | codes[i + 1] << 8 | codes[i + 2]) in ZERO_WIDTH_ESCAPED_CONTROLS):
            i += 3
            continue
        if (code == 0x05 and i + 1 < len(codes) and dynamic_strings is not None and
                (token := (code << 8 | codes[i + 1])) in DYNAMIC_FIXED_CONTROLS):
            word_width += dynamic_strings[token][1]
            i += 2
            continue
        if (name := name_control_at(codes, i)) is not None:
            token, name_width = name
            if token in ROM_NAME_INSERT_CONTROLS:
                chars = MAX_ROM_NAME_CHARS
            elif token in PLAYER_NAME_INSERT_CONTROLS:
                chars = MAX_PLAYER_NAME_CHARS
            else:
                chars = MAX_INPUT_NAME_CHARS
            word_width += chars * max(widths.values())
            i += name_width
            continue
        if (code == 0x06 and i + 2 < len(codes) and
                (code << 16 | codes[i + 1] << 8 | codes[i + 2]) in NUMERIC_INSERT_CONTROLS):
            word_width += numeric_width
            i += 3
            continue
        if (code == 0x05 and i + 2 < len(codes) and dynamic_strings is not None and
                (code << 16 | codes[i + 1] << 8 | codes[i + 2]) in CONTEXT_DYNAMIC_CONTROLS):
            word_width += context_dynamic_width(dynamic_strings)
            i += 3
            continue
        if (code == 0x05 and i + 2 < len(codes) and dynamic_strings is not None and
                (label := (code << 16 | codes[i + 1] << 8 | codes[i + 2])) in dynamic_strings):
            word_width += dynamic_strings[label][1]
            i += 3
            continue
        if code == 0x20:
            if word_width:
                if word_width > 128:
                    return False
                limit = 128 if line_count == 1 else 120
                trial = line_width + (spaces * space_width if line_width else 0) + word_width
                if trial > limit:
                    line_count += 1
                    line_width = word_width
                    if word_width > 120:
                        return False
                else:
                    line_width = trial
                word_width = spaces = 0
            spaces += 1
            i += 1
            continue
        glyph = glyph_for_code.get(code)
        if glyph is None:
            return False
        word_width += widths[glyph]
        i += 1
    if word_width:
        if word_width > 128:
            return False
        limit = 128 if line_count == 1 else 120
        if line_width + (spaces * space_width if line_width else 0) + word_width > limit:
            line_count += 1
            if word_width > 120:
                return False
    return line_count <= 2


_CONTEXT_FIT_CACHE: dict[str, bool] = {}


def page_fits_vwf_context(page: str, glyph_for_code: dict[int, str], widths: dict[str, int],
                          dynamic_strings: dict[int, tuple[str, int]] | None = None) -> bool:
    """Check a page including every value its context-selected controls can insert.

    A context control (05E4xx) expands to a bank-9 label whose internal spaces are
    ordinary VWF word breaks. Reserving the widest whole label as one unbreakable
    word overestimates pages such as ``{05E4FE}+{05E4FC}``; test every candidate
    label actually inserted instead, using the renderer's normal word-wrap rule.
    """
    if page_fits_vwf(page, glyph_for_code, widths, dynamic_strings):
        return True
    cached = _CONTEXT_FIT_CACHE.get(page)
    if cached is not None:
        return cached
    if not dynamic_strings:
        return False
    labels = sorted({text for token, (text, _width) in dynamic_strings.items()
                     if 0x05C000 <= token <= 0x05C0FF})
    matches = [(m.start(), m.end(), int(m.group(1), 16))
               for m in re.finditer(r"\{([0-9A-Fa-f]+)\}", page)
               if int(m.group(1), 16) in CONTEXT_DYNAMIC_CONTROLS]
    if not labels or not matches or len(labels) ** len(matches) > 2_000_000:
        _CONTEXT_FIT_CACHE[page] = False
        return False
    pieces: list[str | None] = []
    last = 0
    for start, end, _token in matches:
        pieces.append(page[last:start])
        pieces.append(None)
        last = end
    pieces.append(page[last:])
    for combo in itertools.product(labels, repeat=len(matches)):
        parts = iter(combo)
        expanded = "".join(next(parts) if part is None else part for part in pieces)
        if not page_fits_vwf(expanded, glyph_for_code, widths, dynamic_strings):
            _CONTEXT_FIT_CACHE[page] = False
            return False
    _CONTEXT_FIT_CACHE[page] = True
    return True


def split_page_vwf(encoded: bytes, glyph_for_code: dict[int, str],
                   widths: dict[str, int],
                   dynamic_strings: dict[int, tuple[str, int]] | None = None) -> list[bytes] | None:
    """Split a safe English page into two-line VWF pages at word boundaries.

    Each added page break replaces the separating space, so automatic pagination does not
    consume additional bytes from the original string slot. A single word wider than a line
    cannot be repaired here and remains on the stock renderer.
    """
    space_width = widths[" "]
    numeric_width = MAX_DYNAMIC_NUMBER_CHARS * max(widths[ch] for ch in "0123456789-")
    words: list[tuple[bytes, int]] = []
    current = bytearray()
    current_width = 0
    i = 0
    while i < len(encoded):
        code = encoded[i]
        if code == 0x03 and i + 1 < len(encoded):
            width = token_width(encoded, i)
            if i + width > len(encoded):
                return None
            current.extend(encoded[i:i + width])
            i += width
            continue
        if (code == 0x05 and i + 2 < len(encoded) and
                (code << 16 | encoded[i + 1] << 8 | encoded[i + 2]) in ZERO_WIDTH_ESCAPED_CONTROLS):
            current.extend(encoded[i:i + 3])
            i += 3
            continue
        if (code == 0x05 and i + 1 < len(encoded) and dynamic_strings is not None and
                (token := (code << 8 | encoded[i + 1])) in DYNAMIC_FIXED_CONTROLS):
            current.extend(encoded[i:i + 2])
            current_width += dynamic_strings[token][1]
            i += 2
            continue
        if code == 0x20:
            if current_width:
                words.append((bytes(current), current_width))
                current.clear()
                current_width = 0
            i += 1
            continue
        if (name := name_control_at(encoded, i)) is not None:
            token, name_width = name
            current.extend(encoded[i:i + name_width])
            if token in ROM_NAME_INSERT_CONTROLS:
                chars = MAX_ROM_NAME_CHARS
            elif token in PLAYER_NAME_INSERT_CONTROLS:
                chars = MAX_PLAYER_NAME_CHARS
            else:
                chars = MAX_INPUT_NAME_CHARS
            current_width += chars * max(widths.values())
            i += name_width
            continue
        if (code == 0x06 and i + 2 < len(encoded) and
                (code << 16 | encoded[i + 1] << 8 | encoded[i + 2]) in NUMERIC_INSERT_CONTROLS):
            current.extend(encoded[i:i + 3])
            current_width += numeric_width
            i += 3
            continue
        if (code == 0x05 and i + 2 < len(encoded) and dynamic_strings is not None and
                (code << 16 | encoded[i + 1] << 8 | encoded[i + 2]) in CONTEXT_DYNAMIC_CONTROLS):
            current.extend(encoded[i:i + 3])
            current_width += context_dynamic_width(dynamic_strings)
            i += 3
            continue
        if (code == 0x05 and i + 2 < len(encoded) and dynamic_strings is not None and
                (label := (code << 16 | encoded[i + 1] << 8 | encoded[i + 2])) in dynamic_strings):
            current.extend(encoded[i:i + 3])
            current_width += dynamic_strings[label][1]
            i += 3
            continue
        char = glyph_for_code.get(code)
        if char is None:
            return None
        current.append(code)
        current_width += widths[char]
        i += 1
    if current:
        words.append((bytes(current), current_width))
    if any(word_width > 128 for _word, word_width in words):
        return None

    pages: list[bytes] = []
    page = bytearray()
    line = 0
    line_width = 0
    for word, word_width in words:
        if not page:
            page.extend(word)
            line_width = word_width
        elif line_width + space_width + word_width <= (128 if line == 0 else 120):
            page.append(0x20)
            page.extend(word)
            line_width += space_width + word_width
        elif line == 0:
            if word_width > 120:
                pages.append(bytes(page))
                page = bytearray(word)
                line_width = word_width
            else:
                page.append(0x20)
                page.extend(word)
                line = 1
                line_width = word_width
        else:
            pages.append(bytes(page))
            page = bytearray(word)
            line = 0
            line_width = word_width
    if page or not pages:
        pages.append(bytes(page))
    return pages


def cased_text(english: str, address: int) -> str:
    """The upper and lower case form of a script line, same length; menu banks keep their capitals (D56).

    A line that gains an apostrophe is drawn from a dialogue bank, so the copy in its old place goes without.
    """
    if not dialogue_case.is_story(address):
        return english
    from vwf_expanded_text import ENTRIES       # casing fixes are written for the text there, where a line has one
    return dialogue_case.convert(english, None if address in ENTRIES else address).replace("'", "")


def prepare_full_translation(image: bytearray, source: bytes) -> tuple[bytearray, dict[str, object]]:
    """Compact legacy padding and mark safe translated pages for the production VWF path."""
    lookup, _widths_by_glyph, _widths_ascii, _glyphs = font_tables()
    del lookup
    meta = json.loads((OUT / "font.json").read_text(encoding="utf-8"))
    chars = meta["charset"]
    raw_widths = (OUT / "widths.bin").read_bytes()
    widths = {ch: raw_widths[i] for i, ch in enumerate(chars)}
    glyph_for_code = glyph_for_encoded_code()
    dynamic_strings = dynamic_label_strings(image, glyph_for_code, widths)
    marker_bits = bytearray(MARKER_SIZE)
    # build.py runs form_descriptions.py before this stage. That routine can
    # repoint short encyclopedia strings into bank 3's tail so the fixed 2x16
    # costume page is fully cleared. Those addresses intentionally no longer
    # contain the translation bytes; they are UI descriptions, not dialogue
    # candidates, and must remain on the stock fixed-cell renderer.
    import form_descriptions
    description_rows = form_descriptions.entries(source)
    description_addresses = {off for _table, off in description_rows}
    # costume_names.py and menu_names.py repack these strings; the translation rows only document the original slots.
    import costume_names
    import menu_names
    import packed_labels
    repacked_name_rows = costume_names.string_addresses(source) | set(range(*menu_names.OLD_TRAITS))
    repacked_name_rows.update(old for _, _, group in packed_labels.GROUPS for old, _ in group)
    # These records carry a two-byte type prefix ("1 " / "2 "), while the
    # SKL screen also addresses their English body directly at +2. The manual
    # translation intentionally writes that body so both readers get the same
    # text. Do not mistake the resulting full-record byte mismatch for a lost
    # translation; keep these menu records on the fixed-layout native path.
    manual_body_addresses = {
        _addr for _name, _line, _addr, _jp, _en in
        text_insert._read_table(text_insert.MANUAL, "manual.txt")
    }
    counts = {"translation_rows": 0, "rewritten_rows": 0, "vwf_pages": 0,
              "auto_page_breaks": 0,
              "native_pages_unsafe": 0, "native_pages_overflow": 0,
              "native_fixed_layout": 0, "native_overlaid": 0,
              "base_differences": 0, "base_difference_addresses": [], "bytes_saved": 0}
    rows = text_insert.load_translations()
    rows_by_address = {row[2]: row for row in rows}
    # Legacy extracts split these logical messages at the zero operand in
    # 06 E8 00. Keep both physical fragment addresses stable, but validate and
    # mark the entire message together. The zero is consumed by 13CD, not by
    # the text terminator handler.
    completion_fragments = {0x07690F: 0x07691F, 0x08BC42: 0x08BC52,
                            0x08F9C9: 0x08F9D9, 0x093B75: 0x093B85}
    # Recover logical item messages whose zero high operand split the legacy
    # extraction. Keep physical addresses intact, and measure complete pages
    # across all fragments before deciding whether to mark them for VWF.
    from dialogue_stream import tokens as dialogue_tokens
    item_streams = []
    covered_item_rows = set()
    for address in sorted(rows_by_address):
        if address in covered_item_rows:
            continue
        stream = list(dialogue_tokens(source, address))
        embedded = [(pos, raw) for pos, raw in stream
                    if len(raw) == 4 and raw[:2] == b"\x05\xc8" and 0 in raw[2:]]
        if not embedded:
            continue
        for pos, raw in embedded:
            if image[pos:pos + len(raw)] != raw:
                raise SystemExit(f"item operand moved at {pos:06X}")
        end = stream[-1][0]
        covered_item_rows.update(at for at in rows_by_address if address <= at <= end)
        item_streams.append((address, end))
    # These lines are cut at a zero operand, so they keep their length and take their case in place (D56).
    for address in sorted(covered_item_rows | set(completion_fragments) | set(completion_fragments.values())):
        name, line, _address, japanese, english = rows_by_address[address]
        if not dialogue_case.is_story(address):
            continue
        before, cased = text_insert.encode(english), dialogue_case.convert(english, address)
        if image[address:address + len(before)] != before:
            raise SystemExit(f"split item message differs from the script at {address:06X}")
        image[address:address + len(before)] = text_insert.encode_dialogue(cased)
        rows_by_address[address] = (name, line, address, japanese, cased)
    rows = [rows_by_address[row[2]] for row in rows]
    counts["logical_item_streams"] = len(item_streams)
    counts["logical_stream_rows"] = [f"{at:06X}" for at in sorted(
        covered_item_rows | set(completion_fragments) | set(completion_fragments.values()))]
    for address, end in item_streams:
        page_tokens = []
        for pos, raw in dialogue_tokens(image, address):
            if pos > end:
                raise SystemExit(f"item stream exceeds original boundary at {address:06X}")
            if raw not in (b"\0", b"\x02"):
                page_tokens.append((pos, raw))
                continue
            if not page_tokens:
                continue
            measured = []
            supported = True
            for _pos, token in page_tokens:
                if len(token) == 4 and token[:2] == b"\x05\xc8":
                    key = (0x05C000 | token[2]) if token[-1] == 0 else int.from_bytes(token, "big")
                    label = dynamic_strings.get(key)
                    if label is None:
                        supported = False
                        break
                    measured.append(label[0])
                else:
                    measured.append("{" + token.hex() + "}")
            fits = supported and page_fits_vwf("".join(measured), glyph_for_code,
                                               widths, dynamic_strings)
            if fits:
                for token_pos, token in page_tokens:
                    if token[0] in (3, 4, 5, 6) or token[0] >= 0x20:
                        marker_bits[token_pos >> 3] |= 1 << (token_pos & 7)
                counts["vwf_pages"] += 1
            else:
                counts["native_pages_unsafe" if not supported else "native_pages_overflow"] += 1
            page_tokens = []
    for _name, _line, address, _jp, english in rows:
        row_address = address
        counts["translation_rows"] += 1
        if address in VWF_FIXED_UI_ROWS or address in description_addresses:
            counts["native_fixed_layout"] += 1
            continue
        if address in covered_item_rows:
            continue
        if address in completion_fragments.values():
            continue
        if address in completion_fragments:
            tail = completion_fragments[address]
            prefix = text_insert.encode_dialogue(english)
            suffix = text_insert.encode_dialogue(rows_by_address[tail][4])
            complete = english + "{00}" + rows_by_address[tail][4]
            expected = prefix + b"\0" + suffix + b"\0"
            if (len(prefix) != tail - address - 1 or
                    source[tail - 3:tail] != b"\x06\xe8\0" or
                    image[address:address + len(expected)] != expected):
                raise SystemExit(f"completion fragment boundary mismatch at {address:06X}")
            if not all(page_fits_vwf(page, glyph_for_code, widths, dynamic_strings)
                       for page in complete.split("|") if page):
                raise SystemExit(f"completion message overflows at {address:06X}")
            # Only mark dispatch opcodes and printable bytes, never operands.
            offset = 0
            while offset < len(expected) - 1:
                code = expected[offset]
                if code in (3, 4, 5, 6) or code >= 0x20:
                    absolute = address + offset
                    marker_bits[absolute >> 3] |= 1 << (absolute & 7)
                offset += (2 if code in (3, 4) else 3 if code in (5, 6) else 1)
            counts["vwf_pages"] += 1
            continue
        if address % 0x4000 == 0:
            bank_id = address // 0x4000
            if text_insert.encode(english)[0] != bank_id or image[address] != bank_id:
                raise SystemExit(f"bank-ID prefix mismatch at {address:06X}")
            # Bank IDs are metadata before the dialogue entry. Never measure,
            # mark or compact the ID as a glyph; preserve the bank's first byte.
            address += 1
            english = without_bank_id(english)
        original = text_insert.encode(english)
        end = source.find(b"\x00", address)
        if end < 0 or address >= len(source):
            counts["base_differences"] += 1
            counts["base_difference_addresses"].append(f"{address:06X} { _name }:{_line}")
            continue
        slot = end - address
        # An overlapping row may already have put this text in upper and lower case.
        present = bytes(image[address:address + len(original)])
        if ((present != original and present != text_insert.encode_dialogue(cased_text(english, row_address))) or
                image[address + len(original)] != 0):
            if address in description_addresses or address in repacked_name_rows:
                counts["native_fixed_layout"] += 1
                continue
            if (image[address:address + 2] in (b"1 ", b"2 ") and
                    address + 2 in manual_body_addresses):
                counts["native_overlaid"] += 1
                continue
            counts["base_differences"] += 1
            counts["base_difference_addresses"].append(f"{address:06X} { _name }:{_line}")
            continue
        english = cased_text(english, row_address)

        if address in VWF_PRESERVE_LAYOUT_ROWS:
            # Reflow/space compaction would shift the next page away from the
            # game's interior pointer. Preserve the hand-aligned stream bytes,
            # but still validate and mark every printable glyph for VWF.
            encoded = text_insert.encode_dialogue(english)
            image[address:address + len(encoded)] = encoded
            for page in english.split("|"):
                compact = re.sub(r" +", " ", page.strip())
                if compact and not page_fits_vwf(compact, glyph_for_code, widths, dynamic_strings):
                    raise SystemExit(f"preserved VWF page overflows at {address:06X}: {page!r}")
            for offset, code in enumerate(encoded):
                if 0x20 <= code <= 0x7E or code == 0xA1:
                    absolute = address + offset
                    marker_bits[absolute >> 3] |= 1 << (absolute & 7)
            counts["vwf_pages"] += sum(bool(page.strip()) for page in english.split("|"))
            continue

        pages = english.split("|")
        emitted = bytearray()
        page_marks: list[tuple[int, list[int]]] = []
        for page_index, page in enumerate(pages):
            compact = re.sub(r" +", " ", page.strip())
            # These fragments end inside 05 C8 xx 00. Their next byte lives
            # at a separately addressed fragment; keep prefix offsets exact.
            if address in (0x0847DB, 0x08F5D4, 0x06410F, 0x064415, 0x0644C4,
                           0x07BABA, 0x07BEDC, 0x087F2F, 0x093333):
                compact = page
            candidate = text_insert.encode_dialogue(compact)
            codes = text_insert.encode_dialogue(page)
            safe = address not in VWF_NATIVE_LAYOUT_ROWS
            # Keep 0x03 parameter controls in the stream; their native handler
            # returns to the glyph loop without changing the dialogue map.
            # Dynamic insertions are limited to known player-name controls,
            # immutable bank-9 05C0xx labels, and observed decimal forms.
            i = 0
            while safe and i < len(codes):
                if codes[i] == 0x03 and i + 1 < len(codes):
                    i += token_width(codes, i)
                    safe = i <= len(codes)
                elif codes[i] == 0x01:
                    i += 1
                elif (codes[i] == 0x05 and i + 2 < len(codes) and
                      (codes[i] << 16 | codes[i + 1] << 8 | codes[i + 2]) in ZERO_WIDTH_ESCAPED_CONTROLS):
                    i += 3
                elif (codes[i] == 0x05 and i + 1 < len(codes) and
                      (codes[i] << 8 | codes[i + 1]) in DYNAMIC_FIXED_CONTROLS):
                    i += 2
                elif (name := name_control_at(codes, i)) is not None:
                    i += name[1]
                elif (codes[i] == 0x06 and i + 2 < len(codes) and
                      (codes[i] << 16 | codes[i + 1] << 8 | codes[i + 2]) in NUMERIC_INSERT_CONTROLS):
                    i += 3
                elif (codes[i] == 0x05 and i + 2 < len(codes) and
                      (codes[i] << 16 | codes[i + 1] << 8 | codes[i + 2]) in CONTEXT_DYNAMIC_CONTROLS):
                    i += 3
                elif (codes[i] == 0x05 and i + 2 < len(codes) and
                      (label := (codes[i] << 16 | codes[i + 1] << 8 | codes[i + 2])) in dynamic_strings):
                    i += 3
                elif codes[i] < 0x20 or codes[i] not in glyph_for_code:
                    safe = False
                else:
                    i += 1
            page_source = address + len(emitted)
            fits = (safe and page_source not in VWF_NATIVE_PAGE_STARTS and
                    page_fits_vwf_context(compact, glyph_for_code, widths, dynamic_strings))
            chunks = ([candidate] if fits else
                      split_page_vwf(candidate, glyph_for_code, widths, dynamic_strings)
                      if safe and page_source not in VWF_NATIVE_PAGE_STARTS else None)
            if chunks is not None:
                for chunk_index, chunk in enumerate(chunks):
                    if chunk_index:
                        emitted.append(0x02)
                        counts["auto_page_breaks"] += 1
                    page_start = len(emitted)
                    emitted.extend(chunk)
                    glyph_offsets = []
                    i = 0
                    while i < len(chunk):
                        code = chunk[i]
                        if (name := name_control_at(chunk, i)) is not None:
                            # At 408D C707 still points at the 0x04 prefix;
                            # marker selection must happen before 4154 advances it.
                            glyph_offsets.append(page_start + i)
                            i += name[1]
                            continue
                        if (code == 0x05 and i + 2 < len(chunk) and
                                (code << 16 | chunk[i + 1] << 8 | chunk[i + 2]) in ZERO_WIDTH_ESCAPED_CONTROLS):
                            glyph_offsets.append(page_start + i)
                            i += 3
                            continue
                        if (code == 0x05 and i + 1 < len(chunk) and
                                (code << 8 | chunk[i + 1]) in DYNAMIC_FIXED_CONTROLS):
                            glyph_offsets.append(page_start + i)
                            i += 2
                            continue
                        if (code == 0x06 and i + 2 < len(chunk) and
                                (code << 16 | chunk[i + 1] << 8 | chunk[i + 2]) in NUMERIC_INSERT_CONTROLS):
                            # The runtime formatter's decimal output is drawn
                            # through the same dynamic-buffer path as a name.
                            glyph_offsets.append(page_start + i)
                            i += 3
                            continue
                        if (code == 0x05 and i + 2 < len(chunk) and
                                (code << 16 | chunk[i + 1] << 8 | chunk[i + 2]) in CONTEXT_DYNAMIC_CONTROLS):
                            # The game resolves this token through a three-byte WRAM
                            # record and the shared bank-9 label table at runtime.
                            glyph_offsets.append(page_start + i)
                            i += 3
                            continue
                        if (code == 0x05 and i + 2 < len(chunk) and
                                (label := (code << 16 | chunk[i + 1] << 8 | chunk[i + 2])) in dynamic_strings):
                            # The ROM label table is immutable during this
                            # string; marker activation selects their dynamic
                            # source through the stock insertion handler.
                            glyph_offsets.append(page_start + i)
                            i += 3
                            continue
                        if code == 0x03 and i + 1 < len(chunk):
                            # At 408D the text cursor still identifies the
                            # control opcode, before 4154 consumes its parameter.
                            glyph_offsets.append(page_start + i)
                            i += token_width(chunk, i)
                            continue
                        if 0x20 <= code <= 0x7E or code == 0xA1:
                            glyph_offsets.append(page_start + i)
                        i += 1
                    page_marks.append((address, glyph_offsets))
                    counts["vwf_pages"] += 1
            else:
                emitted.extend(text_insert.encode(page.upper()))     # the original font has capitals only
                if safe:
                    counts["native_pages_overflow"] += 1
                else:
                    counts["native_pages_unsafe"] += 1
            if page_index < len(pages) - 1:
                emitted.append(0x02)
        if len(emitted) > slot:
            # Compaction should never grow a record; if an encoder edge case does, keep it native.
            counts["native_pages_overflow"] += len(page_marks)
            counts["vwf_pages"] -= len(page_marks)
            emitted = bytearray(original)
            page_marks.clear()
        if emitted != original:
            image[address:address + len(emitted)] = emitted
            image[address + len(emitted)] = 0
            counts["rewritten_rows"] += 1
            counts["bytes_saved"] += len(original) - len(emitted)
        for _base, offsets in page_marks:
            for relative in offsets:
                absolute = address + relative
                marker_bits[absolute >> 3] |= 1 << (absolute & 7)
    # A physical text record may also be reachable through an overlapping
    # pointer row. Native-layout exclusions must win over marks from aliases.
    for address in VWF_NATIVE_LAYOUT_ROWS:
        if address >= len(source):
            continue
        end = source.find(b"\x00", address)
        if end < 0:
            continue
        for absolute in range(address, end + 1):
            marker_bits[absolute >> 3] &= ~(1 << (absolute & 7))
    return marker_bits, counts


def golden_tiles(text: str = TEXT, start_pixel: int = 0) -> list[bytes]:
    meta = json.loads((OUT / "font.json").read_text(encoding="utf-8"))
    cs = meta["charset"]
    glyph_table = {ch: font.glyphs()[ch][0] for ch in cs}
    raw_widths = (OUT / "widths.bin").read_bytes()
    widths = {ch: raw_widths[i] for i, ch in enumerate(cs)}
    lines = wrapped_lines(widths, text, start_pixel)
    tiles = []
    for line_text in lines:
        tiles.extend(bytes(tile) for tile in font.to_tiles(
            font.compose(line_text, glyph_table, widths, start_pixel)))
    return tiles


def wrapped_lines(widths: dict[str, int] | None = None, text: str = TEXT,
                  start_pixel: int = 0) -> list[str]:
    if widths is None:
        cs = json.loads((OUT / "font.json").read_text(encoding="utf-8"))["charset"]
        raw = (OUT / "widths.bin").read_bytes()
        widths = {ch: raw[i] for i, ch in enumerate(cs)}
    if "{01}" in text:
        # The production eligibility check has already proven that each
        # authored hard-break segment fits on a single VWF line.
        return text.split("{01}")
    lines = ["", ""]
    pen, line = start_pixel, 0
    for i, ch in enumerate(text):
        word_width = widths[ch]
        if ch != " ":
            for following in text[i + 1:]:
                if following == " ":
                    break
                word_width += widths[following]
        if pen + word_width > 128:
            if line:
                break
            line, pen = 1, start_pixel
        lines[line] += ch
        pen += widths[ch]
    return lines


def text_codes(text: str = TEXT) -> list[int]:
    return list(text_insert.encode(text))


def routine() -> bytes:
    global ASM_LABELS
    a = Asm()
    # One-shot call guard, then clear both 128x8 one-bit line buffers.
    a.emit(0xF3, 0xFA, 0xFF, 0xD2, 0xFE, 0xA5)  # DI; LD A,[D2FF]; CP A5
    a.jr(0x20, "start")
    a.emit(0xFB, 0xC9)                           # already rendered: EI; RET
    a.label("start")
    a.emit(0x3E, 0xA5, 0xEA, 0xFF, 0xD2)          # one-shot sentinel (nonzero is not enough)
    a.emit(0x21, 0x00, 0xD3, 0x01, 0x00, 0x01)
    a.label("clear")
    a.emit(0xAF, 0x22, 0x0B, 0x78, 0xB1)          # (HL+)=0; DEC BC; test BC
    a.jr(0x20, "clear")
    a.emit(0xAF, 0xEA, 0xF0, 0xD2, 0xEA, 0xF1, 0xD2)  # pen,line = 0
    a.emit(0x21, TEXT_ADDR & 0xFF, TEXT_ADDR >> 8)
    a.label("next_char")
    a.emit(0x2A, 0xB7)                             # A=(HL+); OR A
    a.abs(0xCA, "expand")                         # JP Z,expand
    a.emit(0xE5, 0xD6, 0x20, 0x5F, 0x16, LOOKUP_ADDR >> 8, 0x1A)
    a.emit(0xFE, 0xFF)                             # glyph id 0xFF means unsupported
    a.abs(0xCA, "bad_char")
    a.emit(0xEA, 0xF7, 0xD2, 0x5F, 0x16, WIDTH_ADDR >> 8, 0x1A, 0xEA, 0xF2, 0xD2)
    # If pen + advance exceeds 128 px, move this glyph to line 2 or stop if full.
    a.emit(0xFA, 0xF0, 0xD2, 0x47, 0xFA, 0xF2, 0xD2, 0x80, 0xFE, 0x81)
    a.jr(0x38, "draw")                            # JR C,draw (<=128)
    a.emit(0xFA, 0xF1, 0xD2, 0xB7)
    a.abs(0xC2, "full_line")                      # JP NZ,full_line
    a.emit(0x3E, 1, 0xEA, 0xF1, 0xD2, 0xAF, 0xEA, 0xF0, 0xD2)
    a.label("draw")
    # HL = FONT_ADDR + glyph_id * 8.
    a.emit(0xFA, 0xF7, 0xD2, 0x6F, 0x26, 0x00, 0x29, 0x29, 0x29)
    a.emit(0x11, FONT_ADDR & 0xFF, FONT_ADDR >> 8, 0x19)
    a.abs(0xCD, "blit")
    # pen += advance, restore source string pointer from the stack.
    a.emit(0xFA, 0xF0, 0xD2, 0x47, 0xFA, 0xF2, 0xD2, 0x80, 0xEA, 0xF0, 0xD2, 0xE1)
    a.abs(0xC3, "next_char")
    a.label("bad_char")
    a.emit(0xE1)                                    # discard saved source pointer
    a.abs(0xC3, "expand")
    a.label("full_line")
    a.emit(0xE1)                                    # discard saved source pointer
    a.abs(0xC3, "expand")

    # Glyph blitter: OR 8 rows into D300 (line 1) or D380 (line 2), 16 bytes per scanline.
    a.label("blit")
    a.emit(0x3E, 0x08, 0xEA, 0xF3, 0xD2)           # eight glyph rows
    a.emit(0xFA, 0xF0, 0xD2, 0x47, 0xE6, 0x07, 0x4F)  # B=pen; C=pen&7
    a.emit(0xFA, 0xF0, 0xD2, 0xCB, 0x3F, 0xCB, 0x3F, 0xCB, 0x3F, 0x5F)
    a.emit(0x16, 0xD3, 0xFA, 0xF1, 0xD2, 0xB7)
    a.jr(0x28, "blit_row")                         # top buffer starts at D300
    a.emit(0x7B, 0xC6, 0x80, 0x5F)                # bottom buffer offset +0x80
    a.label("blit_row")
    a.emit(0x2A, 0xEA, 0xF4, 0xD2, 0xFA, 0xF0, 0xD2, 0xE6, 0x07, 0x47, 0xFA, 0xF4, 0xD2)
    a.jr(0x28, "right_done")
    a.label("right_shift")
    a.emit(0xCB, 0x3F, 0x05)
    a.jr(0x20, "right_shift")
    a.label("right_done")
    a.emit(0xEA, 0xF5, 0xD2, 0x1A, 0x4F, 0xFA, 0xF5, 0xD2, 0xB1, 0x12)
    a.emit(0xFA, 0xF0, 0xD2, 0xE6, 0x07, 0x47, 0x3E, 0x08, 0x90, 0x47, 0xFA, 0xF4, 0xD2)
    a.label("spill_shift")
    a.emit(0xCB, 0x27, 0x05)
    a.jr(0x20, "spill_shift")
    a.emit(0x4F, 0x13, 0x1A, 0xB1, 0x12, 0x1B)
    # DE += 16, repeat for each of eight glyph rows.
    a.emit(0x7B, 0xC6, 0x10, 0x5F, 0xFA, 0xF3, 0xD2, 0x3D, 0xEA, 0xF3, 0xD2)
    a.emit(0xB7)
    a.jr(0x20, "blit_row")
    a.emit(0xC9)

    # Expand both line bitmaps into 32 tiles in D400..D5FF, then construct queue records.
    a.label("expand")
    a.emit(0x11, 0x00, 0xD4, 0x0E, 0x00, 0x21, 0x00, 0xD3)
    a.label("top_tile")
    a.emit(0x79, 0x6F, 0x26, 0xD3, 0x06, 0x08)
    a.label("top_row")
    a.emit(0x7E, 0x12, 0x13, 0x12, 0x13, 0x7D, 0xC6, 0x10, 0x6F, 0x05)
    a.jr(0x20, "top_row")
    a.emit(0x0C, 0x79, 0xFE, 0x10)
    a.jr(0x20, "top_tile")
    a.emit(0x0E, 0x00)
    a.label("bottom_tile")
    a.emit(0x79, 0xC6, 0x80, 0x6F, 0x26, 0xD3, 0x06, 0x08)
    a.label("bottom_row")
    a.emit(0x7E, 0x12, 0x13, 0x12, 0x13, 0x7D, 0xC6, 0x10, 0x6F, 0x05)
    a.jr(0x20, "bottom_row")
    a.emit(0x0C, 0x79, 0xFE, 0x10)
    a.jr(0x20, "bottom_tile")

    # Emit 32 [03, copy-header(4), map-write(3)] commands, then enter the
    # engine's state-8 input wait with 01. In this queue language, 02 is a
    # map-write command (it is not the source-text page-break control).
    a.emit(0x21, STREAM_WRAM & 0xFF, STREAM_WRAM >> 8, 0x11, 0x00, 0xD4, 0x0E, 0x00)
    a.label("queue")
    a.emit(0x3E, 0x03, 0x22, 0x79, 0xE6, 0x0F, 0xCB, 0x37, 0x22)  # marker, VRAM low
    a.emit(0x79, 0xFE, 0x10)
    a.jr(0x38, "top_dest")
    a.emit(0x3E, 0x8F)
    a.jr(0x18, "dest_done")
    a.label("top_dest")
    a.emit(0x3E, 0x8E)
    a.label("dest_done")
    a.emit(0x22, 0x7B, 0x22, 0x7A, 0x22)           # dest hi, source lo, source hi
    a.emit(0x79, 0xFE, 0x10)
    a.jr(0x38, "top_map")
    a.emit(0x79, 0xE6, 0x0F, 0x22, 0x3E, 0x9A, 0x22)
    a.jr(0x18, "map_done")
    a.label("top_map")
    a.emit(0x79, 0xE6, 0x0F, 0xC6, 0xC2, 0x22, 0x3E, 0x99, 0x22)
    a.label("map_done")
    a.emit(0x79, 0xC6, 0xE0, 0x22, 0x7B, 0xC6, 0x10, 0x5F)
    a.jr(0x30, "source_ok")
    a.emit(0x14)
    a.label("source_ok")
    a.emit(0x0C, 0x79, 0xFE, 0x20)
    a.jr(0x20, "queue")
    a.emit(0x3E, 0x01, 0x77)                      # wait for page input
    a.emit(0x3E, STREAM_WRAM & 0xFF, 0xEA, 0x48, 0xC7,
           0x3E, STREAM_WRAM >> 8, 0xEA, 0x49, 0xC7,
           0x3E, 0x07, 0xE0, 0xD4, 0xFB, 0xC9)  # state 7; EI; RET
    code = a.resolve()
    ASM_LABELS = dict(a.labels)
    return code


def name_letter(a: Asm, name_end: int, done: str) -> None:
    """E = code - 0x20 of a character stored in RAM: point E at its glyph, then jump to `done`.

    RAM holds the names of the characters: kana from a Japanese save, capitals from this translation. A capital that comes
    straight after another letter of the same name is drawn small (D57). `name_end` remembers the low byte of the source
    pointer after that letter; C707 already points past the character being drawn.
    """
    a.emit(0x7B, 0xD6, KANA_CODES[0] - 0x20, 0xFE, len(KANA_CODES))
    a.jr(0x30, "not_kana")
    a.emit(0xC6, KANA_INDEX, 0x5F)
    a.jr(0x18, done)
    a.label("not_kana")
    a.emit(0x7B, 0xD6, 0x21, 0xFE, 26)            # A-Z?
    a.jr(0x30, done)
    a.emit(0x21, name_end & 0xFF, name_end >> 8, 0x56,      # D = end of the last letter
           0xFA, 0x07, 0xC7, 0x77, 0x3D, 0xBA)              # remember this one; does it follow directly?
    a.jr(0x20, done)
    a.emit(0x7B, 0xC6, 0x20, 0x5F)                # the small letter


def live_glyph_routine(measure_addr: int = 0x3F1F,
                       page_flag_addr: int | None = None) -> bytes:
    """Consume one game-decoded character from B and add its pixels to the page bitmap."""
    global ASM_LABELS
    meta = json.loads((OUT / "font.json").read_text(encoding="utf-8"))
    dot_id = meta["charset"].index(".")
    a = Asm()
    a.emit(0xF3, 0x78, 0xEA, CHAR_CODE & 0xFF, CHAR_CODE >> 8)  # DI; save B before using it
    if page_flag_addr is not None:
        # Full VWF pages own their line position. The stock column counter is
        # deliberately kept clear, so the private page flag is the sole reset
        # signal and buffer clearing cannot recur at native column boundaries.
        a.emit(0xFA, page_flag_addr & 0xFF, page_flag_addr >> 8, 0xB7)
        a.jr(0x20, "sync_line")
        a.label("start_page")
        a.emit(0x3E, 0x01, 0xEA, page_flag_addr & 0xFF, page_flag_addr >> 8,
               0x21, 0x00, LINE_BITMAP >> 8, 0x01, 0x00, 0x01)
        a.label("clear_bitmap")
        a.emit(0xAF, 0x22, 0x0B, 0x78, 0xB1)
        a.jr(0x20, "clear_bitmap")
        a.emit(0xFA, 0x43, 0xFF, 0xE6, 0x07,
               0xEA, PEN & 0xFF, PEN >> 8,
               0xAF, 0xEA, LINE & 0xFF, LINE >> 8)
        a.jr(0x18, "sync_line")
    if page_flag_addr is None:
        # The fixture and Japanese-baseline tests start each page with reset counters.
        a.emit(0xFA, 0x04, 0xC7, 0xB7)
        a.jr(0x20, "sync_line")
        a.emit(0xFA, 0x05, 0xC7, 0xB7)
        a.jr(0x20, "sync_line")
        a.emit(0x21, 0x00, LINE_BITMAP >> 8, 0x01, 0x00, 0x01)
        a.label("clear_bitmap")
        a.emit(0xAF, 0x22, 0x0B, 0x78, 0xB1)
        a.jr(0x20, "clear_bitmap")
        a.emit(0xFA, 0x43, 0xFF, 0xE6, 0x07,
               0xEA, PEN & 0xFF, PEN >> 8,
               0xAF, 0xEA, LINE & 0xFF, LINE >> 8)
    a.label("sync_line")
    # Honor an explicit stock 0x01 line break as well as our own width-triggered wrap.
    a.emit(0xFA, 0x04, 0xC7, 0x47, 0xFA, LINE & 0xFF, LINE >> 8, 0xB8)
    a.jr(0x28, "read_glyph")
    a.emit(0x78, 0xEA, LINE & 0xFF, LINE >> 8,
           0xFA, 0x43, 0xFF, 0xE6, 0x07, 0xEA, PEN & 0xFF, PEN >> 8)
    a.label("read_glyph")
    a.emit(0xFA, CHAR_CODE & 0xFF, CHAR_CODE >> 8, 0xFE, 0xA1)
    a.jr(0x28, "period")
    a.emit(0xD6, 0x20, 0x5F,
           0xFA, 0x08, 0xC7, 0xCB, 0x7F)          # text in ROM (C708 < 0x80) has a-z on 0x60-0x7A
    a.jr(0x20, "in_ram")
    a.emit(0xAF, 0xEA, NAME_END & 0xFF, NAME_END >> 8)
    a.jr(0x18, "index_ready")
    a.label("in_ram")
    name_letter(a, NAME_END, "index_ready")
    a.label("index_ready")
    a.emit(0x16, LOOKUP_ADDR >> 8, 0x1A)
    a.jr(0x18, "glyph_id")
    a.label("period")
    a.emit(0x3E, dot_id)
    a.label("glyph_id")
    a.emit(0xFE, 0xFF)
    a.abs(0xCA, "done")
    a.emit(0xEA, GLYPH_ID & 0xFF, GLYPH_ID >> 8,
           0x5F, 0x16, WIDTH_ADDR >> 8, 0x1A, 0xEA, WIDTH & 0xFF, WIDTH >> 8)
    # Measure the remaining word from the already-advanced live source pointer in C707.
    a.emit(0xFA, CHAR_CODE & 0xFF, CHAR_CODE >> 8)
    a.abs(0xCD, "measure_word")
    a.emit(0xEA, WORD_WIDTH & 0xFF, WORD_WIDTH >> 8)
    # Line 1 permits 128 px; line 2 permits 120 px so its 15 tiles never use F0.
    a.emit(0xFA, PEN & 0xFF, PEN >> 8, 0x47,
           0xFA, WORD_WIDTH & 0xFF, WORD_WIDTH >> 8, 0x80,
           0xEA, SHIFTED & 0xFF, SHIFTED >> 8,
           0xFA, LINE & 0xFF, LINE >> 8, 0xB7)
    a.jr(0x28, "top_limit")
    a.emit(0xFA, SHIFTED & 0xFF, SHIFTED >> 8, 0xFE, 0x79)  # line 2: sum < 121
    a.jr(0x18, "limit_done")
    a.label("top_limit")
    a.emit(0xFA, SHIFTED & 0xFF, SHIFTED >> 8, 0xFE, 0x81)  # line 1: sum < 129
    a.label("limit_done")
    a.jr(0x38, "draw")
    a.emit(0xFA, LINE & 0xFF, LINE >> 8, 0xB7)
    a.abs(0xC2, "done")
    a.emit(0x3E, 0x01, 0xEA, LINE & 0xFF, LINE >> 8,
           0xEA, 0x04, 0xC7,
           0xFA, 0x43, 0xFF, 0xE6, 0x07, 0xEA, PEN & 0xFF, PEN >> 8)
    # A space that no longer fits ends line 1; drawn, it would indent line 2.
    a.emit(0xFA, CHAR_CODE & 0xFF, CHAR_CODE >> 8, 0xFE, 0x20)
    a.abs(0xCA, "done")
    a.label("draw")
    a.emit(0xFA, GLYPH_ID & 0xFF, GLYPH_ID >> 8,
           0x6F, 0x26, 0x00, 0x29, 0x29, 0x29,
           0x11, FONT_ADDR & 0xFF, FONT_ADDR >> 8, 0x19)
    a.abs(0xCD, "blit")
    a.emit(0xFA, PEN & 0xFF, PEN >> 8, 0x47,
           0xFA, WIDTH & 0xFF, WIDTH >> 8, 0x80,
           0xEA, PEN & 0xFF, PEN >> 8)
    # The native name-control handler can reset the live pen between the
    # inserted RAM-backed name and the following ROM-backed suffix. Remember
    # the final dynamic-name pen so the wrap hook can resume after the name.
    a.emit(0xFA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8, 0xB7)
    a.jr(0x28, "done")
    a.emit(0xFA, 0x17, 0xC7, 0xB7)
    a.jr(0x20, "save_dynamic_pen")  # C717 is nonzero while a ROM-backed insertion is active.
    a.emit(0xFA, 0x08, 0xC7, 0xFE, 0xC0)
    a.jr(0x38, "done")  # A RAM-backed player name is the other supported dynamic source.
    a.label("save_dynamic_pen")
    a.emit(0x3E, 0x01, 0xEA, PAGE_NAME_SEEN & 0xFF, PAGE_NAME_SEEN >> 8,
           0xFA, PEN & 0xFF, PEN >> 8,
           0xEA, PAGE_NAME_PEN & 0xFF, PAGE_NAME_PEN >> 8,
           0xFA, LINE & 0xFF, LINE >> 8,
           0xEA, PAGE_NAME_LINE & 0xFF, PAGE_NAME_LINE >> 8)
    a.label("done")
    a.emit(0xC9)  # The dispatch caller enables interrupts after bank restoration.

    # Glyph blitter: OR shifted rows into one of the two 16-byte-stride line buffers.
    a.label("blit")
    a.emit(0x3E, 0x08, 0xEA, ROW_COUNT & 0xFF, ROW_COUNT >> 8,
           0xFA, PEN & 0xFF, PEN >> 8, 0xE6, 0x07)
    a.emit(0xFA, PEN & 0xFF, PEN >> 8, 0xCB, 0x3F, 0xCB, 0x3F, 0xCB, 0x3F, 0x5F,
           0x16, LINE_BITMAP >> 8, 0xFA, LINE & 0xFF, LINE >> 8, 0xB7)
    a.jr(0x28, "blit_row")
    a.emit(0x7B, 0xC6, 0x80, 0x5F)
    a.label("blit_row")
    a.emit(0x2A, 0xEA, GLYPH_ROW & 0xFF, GLYPH_ROW >> 8,
           0xFA, PEN & 0xFF, PEN >> 8, 0xE6, 0x07, 0x47,
           0xFA, GLYPH_ROW & 0xFF, GLYPH_ROW >> 8)
    a.jr(0x28, "right_done")
    a.label("right_shift")
    a.emit(0xCB, 0x3F, 0x05)
    a.jr(0x20, "right_shift")
    a.label("right_done")
    a.emit(0xEA, SHIFTED & 0xFF, SHIFTED >> 8,
           0x1A, 0x4F, 0xFA, SHIFTED & 0xFF, SHIFTED >> 8, 0xB1, 0x12,
           0xFA, PEN & 0xFF, PEN >> 8, 0xE6, 0x07, 0x47,
           0x3E, 0x08, 0x90, 0x47, 0xFA, GLYPH_ROW & 0xFF, GLYPH_ROW >> 8)
    a.label("spill_shift")
    a.emit(0xCB, 0x27, 0x05)
    a.jr(0x20, "spill_shift")
    a.emit(0x4F, 0x13, 0x1A, 0xB1, 0x12, 0x1B,
           0x7B, 0xC6, 0x10, 0x5F,
           0xFA, ROW_COUNT & 0xFF, ROW_COUNT >> 8, 0x3D,
           0xEA, ROW_COUNT & 0xFF, ROW_COUNT >> 8, 0xB7)
    a.jr(0x20, "blit_row")
    a.emit(0xC9)
    a.label("measure_word")
    a.emit(0xCD, measure_addr & 0xFF, measure_addr >> 8, 0xC9)  # fixed-bank helper returns whole-word advance
    code = a.resolve()
    ASM_LABELS = dict(a.labels)
    return code


def word_measure_helper() -> bytes:
    """Fixed-bank helper: sum advances from current glyph through the next space/control."""
    a = Asm(0x3F1F)
    a.emit(0x21, 0x07, 0xC7, 0x2A, 0x56, 0x5F)   # DE = live source pointer in C707
    a.emit(0xFA, 0x06, 0xC7, 0xEA, 0x00, 0x21)   # map source bank C706
    a.emit(0xFA, CHAR_CODE & 0xFF, CHAR_CODE >> 8, 0xFE, 0xA1)
    a.jr(0x28, "dot_current")
    a.emit(0xFE, 0x20)
    a.jr(0x28, "space_current")
    a.emit(0xD6, 0x20)
    a.jr(0x18, "current_table_index")
    a.label("dot_current")
    a.emit(0x3E, 0x0E)                           # comma / period have equal advances in LIGHT
    a.label("current_table_index")
    a.abs(0xCD, "get_width")
    a.emit(0x4F)
    a.jr(0x18, "future")
    a.label("space_current")
    a.emit(0xAF)
    a.abs(0xCD, "get_width")
    a.emit(0x4F)
    a.jr(0x18, "finish")
    a.label("future")
    a.label("future_loop")
    a.emit(0x1A, 0xB7)
    a.jr(0x28, "finish")
    a.emit(0xFE, 0x07)
    a.jr(0x38, "finish")
    a.emit(0xFE, 0x20)
    a.jr(0x28, "finish")
    a.emit(0xFE, 0xA1)
    a.jr(0x28, "future_dot")
    a.emit(0xFE, 0x7F)
    a.jr(0x30, "finish")
    a.emit(0xD6, 0x20)
    a.jr(0x18, "future_table_index")
    a.label("future_dot")
    a.emit(0x3E, 0x0E)                           # comma / period have equal advances in LIGHT
    a.label("future_table_index")
    a.abs(0xCD, "get_width")
    a.emit(0x81, 0x4F, 0x13)
    a.jr(0x18, "future_loop")
    a.label("finish")
    a.emit(0x3E, FONT_BANK, 0xEA, 0x00, 0x21, 0x79, 0xC9)
    a.label("get_width")
    a.emit(0xC5, 0x47, 0x3E, FONT_BANK, 0xEA, 0x00, 0x21,
           0x78, 0x6F, 0x26, FULL_WIDTH_ASCII_ADDR >> 8, 0x7E, 0x47,
           0xFA, 0x06, 0xC7, 0xEA, 0x00, 0x21, 0x78, 0xC1, 0xC9)
    return a.resolve()


def full_word_measure_helper() -> bytes:
    """Full-build fixed-bank helper; fetch widths from bank 0x80 and restore the source bank."""
    a = Asm(WORD_MEASURE_ADDR)
    a.emit(0x21, 0x07, 0xC7, 0x2A, 0x56, 0x5F,                 # DE = current source pointer
           0xFA, 0x06, 0xC7, 0xEA, 0x00, 0x21,                 # map source bank
           0xFA, CHAR_CODE & 0xFF, CHAR_CODE >> 8)
    a.abs(0xCD, "get_width")
    a.emit(0x4F, 0xFA, CHAR_CODE & 0xFF, CHAR_CODE >> 8, 0xFE, 0x20)
    a.jr(0x28, "finish")
    a.label("future_loop")
    a.emit(0x1A, 0xB7)
    a.jr(0x28, "finish")
    a.emit(0xFE, 0x07)
    a.jr(0x38, "finish")
    a.emit(0xFE, 0x20)
    a.jr(0x28, "finish")
    a.emit(0xFE, 0xA1)
    a.jr(0x28, "measure_next")
    a.emit(0xFE, 0x7F)
    a.jr(0x30, "finish")
    a.label("measure_next")
    a.abs(0xCD, "get_width")
    a.emit(0x81, 0x4F, 0x13)
    a.jr(0x18, "future_loop")
    a.label("finish")
    a.emit(0x3E, FONT_BANK, 0xEA, 0x00, 0x21, 0x79, 0xC9)
    a.label("get_width")
    a.emit(0xC5, 0xD5, 0xE5, 0x47,                     # preserve BC/DE/HL; B=encoded code
           0x3E, FONT_BANK, 0xEA, 0x00, 0x21,
           0xCB, 0x7A)                           # text in RAM (DE >= 0x8000) has kana on 0x60-0x7A
    a.jr(0x28, "script_width")
    a.emit(0x78, 0xD6, KANA_CODES[0], 0xFE, len(KANA_CODES))
    a.jr(0x30, "script_width")
    a.emit(0xC6, KANA_INDEX)
    a.jr(0x18, "width_index")
    a.label("script_width")
    a.emit(0x78, 0xD6, 0x20)
    a.label("width_index")
    a.emit(0x6F, 0x26, FULL_WIDTH_ASCII_ADDR >> 8, 0x7E, 0x47,
           0xFA, 0x06, 0xC7, 0xEA, 0x00, 0x21, 0x78, 0xE1, 0xD1, 0xC1, 0xC9)
    return a.resolve()


def marker_read_stub() -> bytes:
    """Fixed-bank trampoline: read A's marker bank at HL, AND C, restore the font bank."""
    a = Asm(MARKER_READ_ADDR)
    a.emit(0xEA, 0x00, 0x21, 0x7E, 0xA1, 0x47,
           0x3E, FONT_BANK, 0xEA, 0x00, 0x21, 0x78, 0xC9)
    return a.resolve()


def marker_check_routine(expanded_bank: int | None = None) -> bytes:
    """Select VWF per ROM glyph to avoid stale eligibility across scene transitions."""
    global MARKER_LABELS
    a = Asm(MARKER_CHECK_ADDR)
    # Callers keep interrupts disabled through the banked call and its return
    # stub. Keep this lookup atomic too, and let the caller re-enable interrupts
    # only after the trampoline has restored the original ROM bank.
    a.emit(0xF3)
    a.emit(0x3E, 0xE0)
    # Text remains in source banks 0x01..0x7F. Each marker bank covers eight
    # source banks; at the 40B1 hook C707:C708 points at the character being tested.
    a.emit(0xFA, 0x06, 0xC7, 0xB7)
    a.abs(0xCA, "unmarked")
    if expanded_bank is not None:
        # Skip the redirect helper in 92. Only payload banks are VWF-only.
        a.emit(0xFE, expanded_bank)
        a.abs(0xCA, "marked")
        a.emit(0xFE, EXTRA_DIALOGUE_BANK)
        a.jr(0x38, "check_native")
        a.emit(0xFE, DIALOGUE_BANK_END)
        a.abs(0xDA, "marked")
        a.emit(0xFE, LATE_DIALOGUE_BANKS.start)
        a.jr(0x38, "check_native")
        a.emit(0xFE, LATE_DIALOGUE_BANKS.stop)
        a.abs(0xDA, "marked")
        a.label("check_native")
    a.emit(0xFE, 0x80)
    a.jr(0x30, "unmarked")
    a.emit(0xEA, MARKER_SOURCE_BANK & 0xFF, MARKER_SOURCE_BANK >> 8,
           0x21, 0x07, 0xC7, 0x2A, 0x56, 0x5F, 0x6F, 0x62)
    a.emit(0x7D, 0xE6, 0x07, 0x5F, 0x0E, 0x01)
    a.label("mask_loop")
    a.emit(0x7B, 0xB7)
    a.jr(0x28, "mask_done")
    a.emit(0xCB, 0x21, 0x1D)
    a.jr(0x18, "mask_loop")
    a.label("mask_done")
    a.emit(0xCB, 0x3C, 0xCB, 0x1D, 0xCB, 0x3C, 0xCB, 0x1D,
           0xCB, 0x3C, 0xCB, 0x1D, 0x11, 0x00, 0xF8, 0x19,
           0xFA, MARKER_SOURCE_BANK & 0xFF, MARKER_SOURCE_BANK >> 8,
           0xE6, 0x07, 0x47)
    # The packed marker bitmap advances 0x800 bytes per source bank. Build
    # this offset with repeated additions; the old rotate/add path shifted by
    # four rather than eight, so many pages fell back at later text positions.
    a.label("marker_bank_offset_loop")
    a.emit(0x78, 0xB7)
    a.jr(0x28, "marker_bank_offset_done")
    a.emit(0x11, 0x00, 0x08, 0x19, 0x05)
    a.jr(0x18, "marker_bank_offset_loop")
    a.label("marker_bank_offset_done")
    a.emit(0x7C, 0xC6, 0x40, 0x67,
           0xFA, MARKER_SOURCE_BANK & 0xFF, MARKER_SOURCE_BANK >> 8,
           0xCB, 0x3F, 0xCB, 0x3F, 0xCB, 0x3F, 0xC6, 0x81,
           0xCD, MARKER_READ_ADDR & 0xFF, MARKER_READ_ADDR >> 8, 0xB7)
    a.jr(0x28, "unmarked")
    a.label("marked")
    a.emit(0xFA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8, 0xFE, 0x5A)
    a.jr(0x28, "active_keep")
    a.emit(0x3E, 0x5A, 0xEA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8,
           0xAF, 0xEA, PAGE_DRAWN & 0xFF, PAGE_DRAWN >> 8,
           0x21, 0x00, LINE_BITMAP >> 8, 0x01, 0x00, 0x01)
    a.label("clear_page_bitmap")
    a.emit(0xAF, 0x22, 0x0B, 0x78, 0xB1)
    a.jr(0x20, "clear_page_bitmap")
    a.label("active_keep")
    a.emit(0x3E, 0xA5, 0xEA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8,
           0x3E, 0x01, 0xC9)
    a.label("unmarked")
    a.emit(0xAF, 0xEA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8,
           0x3E, 0xA5, 0xEA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8,
           0xAF, 0xC9)
    code = a.resolve()
    MARKER_LABELS = dict(a.labels)
    return code


def display_copy_wram_wrapper() -> bytes:
    """Select WRAM bank 2 only for VWF tile sources (LINE_TILES, two pages)."""
    a = Asm(COPY_WRAPPER_ADDR)
    # Preserve the caller's SVBK: VBlank may interrupt the dispatcher while
    # it is using bank 2, so restoring a hard-coded bank 1 corrupts page state.
    a.emit(0xC5, 0xE5, 0xF0, 0x70, 0xE6, 0x07, 0x47,
           0x23, 0x23, 0x23, 0x7E, 0xFE, LINE_TILES >> 8)
    a.jr(0x28, "copy_bank2")
    a.emit(0xFE, (LINE_TILES >> 8) + 1)
    a.jr(0x28, "copy_bank2")
    a.emit(0x3E, 0x01, 0xE0, 0x70)
    a.jr(0x18, "copy_selected")
    a.label("copy_bank2")
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)
    a.label("copy_selected")
    a.emit(0xE1, 0xCD, 0xF8, 0x15, 0xF5, 0x78, 0xE0, 0x70, 0xF1, 0xC1, 0xC9)
    return a.resolve()


def ram_init_routine() -> bytes:
    """Do the boot code's RAM fill, then clear the renderer's variables.

    On the original Game Boy the fill leaves AA in them, which reads as "a name was just inserted" on the first page.
    In colour mode they are in bank 2, which nothing else clears.
    """
    a = Asm(RAM_INIT_ADDR)
    a.emit(0xCD, 0x50, 0x06)
    a.select_wram(VWF_WRAM_BANK)
    a.emit(0x21, RENDERER_VARS & 0xFF, RENDERER_VARS >> 8, 0x06, RENDERER_VARS_SIZE, 0xAF)
    a.label("clear")
    a.emit(0x22, 0x05)
    a.jr(0x20, "clear")
    a.select_wram(1)
    a.emit(0xC9)
    return a.resolve()


def full_dispatch_routine() -> bytes:
    """Use source-page markers to VWF-render eligible translated dialogue and keep other pages native.

    Renderer state lives in switchable WRAM bank 2 (SVBK=2); the game's VBlank sound driver keeps its
    state in bank 1 (D000-DFFF). Every entry masks interrupts before selecting bank 2 and restores
    bank 1 before EI (or any call that could enable interrupts): an ISR entered with SVBK=2 reads
    bank-2 bytes as sound state, clears NR51 and pauses the music for several frames.
    """
    global DISPATCH_LABELS
    a = Asm(DISPATCH_ADDR)
    a.label("wrap_entry")
    a.emit(0xF5, 0xF3)                                # PUSH AF; DI (SVBK switch is atomic)
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)           # LD A,2; LDH (SVBK),A
    a.emit(0xC5, 0xD5, 0xE5,                          # PUSH BC; PUSH DE; PUSH HL
           0xFA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8, 0xB7)
    a.jr(0x20, "wrap_name_pending")
    a.emit(0xFA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8, 0xFE, 0xA5)
    a.jr(0x28, "wrap_marker_done")
    a.jr(0x18, "wrap_marker_lookup")
    a.label("wrap_name_pending")
    # Carry VWF to a ROM suffix only if a dynamic name glyph was actually drawn;
    # the token can instead launch name entry and persist across scenes.
    a.emit(0xFA, 0x17, 0xC7, 0xB7)
    a.jr(0x20, "wrap_name_dynamic")  # C717 counts active ROM-backed substitutions.
    a.emit(0xFA, 0x08, 0xC7, 0xFE, 0xC0)
    a.jr(0x30, "wrap_name_dynamic")  # JR NC: pointer >= C000 is dynamic name data.
    a.emit(0xFA, PAGE_NAME_SEEN & 0xFF, PAGE_NAME_SEEN >> 8, 0xB7)
    a.jr(0x20, "wrap_name_suffix")
    a.label("wrap_clear_stale_name")
    a.emit(0xAF, 0xEA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8,
           0xEA, PAGE_NAME_SEEN & 0xFF, PAGE_NAME_SEEN >> 8,
           0xEA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8)
    a.jr(0x18, "wrap_marker_lookup")
    a.label("wrap_name_suffix")
    a.emit(0xAF, 0xEA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8,
           0xEA, PAGE_NAME_SEEN & 0xFF, PAGE_NAME_SEEN >> 8,
           0x3E, 0x5A, 0xEA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8,
           0x3E, 0xA5, 0xEA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8,
           0xFA, PAGE_NAME_PEN & 0xFF, PAGE_NAME_PEN >> 8,
           0xEA, PEN & 0xFF, PEN >> 8,
           0xFA, PAGE_NAME_LINE & 0xFF, PAGE_NAME_LINE >> 8,
           0xEA, LINE & 0xFF, LINE >> 8,
           0x3E, 0x01, 0xEA, PAGE_DRAWN & 0xFF, PAGE_DRAWN >> 8)
    a.jr(0x18, "wrap_marker_done")
    a.label("wrap_name_dynamic")
    a.jr(0x18, "wrap_marker_done")
    a.label("wrap_marker_lookup")
    emit_far_call(a, MARKER_CHECK_ADDR, FONT_BANK)     # DI already; returns with DI
    a.label("wrap_marker_done")
    a.emit(0xE1, 0xD1, 0xC1, 0xF1)
    a.label("marker_return")
    a.emit(
           0xFA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8, 0xFE, 0x5A)
    a.jr(0x28, "wrap_vwf")
    a.select_wram_preserving_af(1)
    a.emit(0xFB)                                      # EI only after SVBK=1
    a.emit(0xFA, 0x05, 0xC7, 0xB9, 0xD2, 0x06, 0x41, 0xC3, 0xB8, 0x40)
    a.label("wrap_vwf")
    a.select_wram_preserving_af(1)
    a.emit(0xFB)
    a.emit(0xC3, 0xB8, 0x40)

    a.label("glyph_entry")
    a.emit(0xF5, 0xF3)                                # PUSH AF; DI
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)
    a.emit(0xFA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8, 0xFE, 0x5A)
    a.jr(0x20, "stock_glyph")
    a.emit(0xF1, 0xF5)
    emit_far_call(a, ROUTINE_ADDR, FONT_BANK)         # DI already; returns with DI
    a.emit(0xF1)
    a.select_wram_preserving_af(1)
    a.emit(0xAF, 0xEA, 0x05, 0xC7, 0xFB)              # XOR A; LD (C705),A; EI
    a.emit(0xC3, 0x86, 0x40)
    a.label("stock_glyph")
    a.emit(0xF1)
    a.select_wram_preserving_af(1)
    a.emit(0xFB)
    a.emit(0x21, 0x48, 0xC7, 0xC3, 0xBE, 0x40)

    a.label("page_entry")
    a.emit(0xF5, 0xF3)                                # PUSH AF; DI
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)
    a.emit(0xFA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8, 0xFE, 0x5A)
    a.jr(0x20, "stock_page")
    # Let the stock handler terminate the previous display queue before the VWF
    # routine installs its own 32 tile-copy/map-write records. Calling it after
    # VWF queue creation overwrites that first 0x03 record with the stock 0x01.
    a.emit(0xF1, 0xF5, 0xC5, 0xD5, 0xE5)
    a.select_wram_preserving_af(1)
    a.emit(0xCD, 0x32, 0x41)                          # CALL 4132 (still masked; tiny)
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)
    a.emit(
           # A stock 0x01 hard break can leave the line counter set to one.
           # Reset both native counters after each VWF page transition so the
           # next page starts at line zero, even when the previous page used
           # an explicit line break.
           0xAF, 0xEA, 0x04, 0xC7, 0xEA, 0x05, 0xC7,
           0xE1, 0xD1, 0xC1, 0xF1, 0xF5)
    emit_far_call(a, FLUSH_ADDR, FONT_BANK)           # DI already; no EI with SVBK=2
    a.emit(0xF1, 0xAF, 0xEA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8,
           0xEA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8,
           0xEA, PAGE_DRAWN & 0xFF, PAGE_DRAWN >> 8,
           0xEA, PAGE_BITMAP & 0xFF, PAGE_BITMAP >> 8)
    a.label("page_flags_cleared")
    a.emit(0xEA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8,
           0xEA, PAGE_NAME_SEEN & 0xFF, PAGE_NAME_SEEN >> 8)
    a.select_wram_preserving_af(1)
    a.emit(0xFB, 0xC9)                                # EI only now SVBK is back to 1
    a.label("stock_page")
    a.emit(0xF1, 0xAF, 0xEA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8,
           0xEA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8,
           0xEA, PAGE_DRAWN & 0xFF, PAGE_DRAWN >> 8,
           0xEA, PAGE_BITMAP & 0xFF, PAGE_BITMAP >> 8)
    a.select_wram_preserving_af(1)
    a.emit(0xFB)
    a.emit(0xC3, 0x32, 0x41)

    a.label("term_entry")
    a.emit(0xF5, 0xF3)                                # PUSH AF; DI
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)
    a.emit(0xFA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8, 0xFE, 0x5A)
    a.jr(0x20, "native_terminator")
    # ROM-backed insertions use C717 just like the stock 4117 handler.
    # Their terminator returns to the parent stream; flushing here clears
    # PAGE_ACTIVE before a following control/page break can consume the page.
    a.emit(0xFA, 0x17, 0xC7, 0xB7)
    a.jr(0x20, "ram_name_terminator")
    # A RAM-backed player name is NUL-terminated inside the larger ROM page.
    # The stock handler resumes at the ROM suffix after this terminator; do not
    # flush/reset the VWF page until that suffix reaches the actual page break.
    a.emit(0xFA, PAGE_NAME_SEEN & 0xFF, PAGE_NAME_SEEN >> 8, 0xB7)
    a.jr(0x28, "flush_vwf_terminator")
    a.emit(0xFA, 0x08, 0xC7, 0xFE, 0xC0)
    a.jr(0x30, "ram_name_terminator")
    a.label("flush_vwf_terminator")
    # Finish the native stream before installing the new copy queue. 4117
    # writes its terminal byte through C748; calling it after the VWF flush
    # destroys the first copy record, leaving short yes/no prompts half drawn.
    a.emit(0xF1, 0xF5, 0xC5, 0xD5, 0xE5)
    a.select_wram_preserving_af(1)
    a.emit(0xCD, 0x17, 0x41)                          # CALL 4117 (still masked; tiny)
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)
    a.emit(0xE1, 0xD1, 0xC1, 0xF1, 0xF5)
    emit_far_call(a, FLUSH_ADDR, FONT_BANK)           # DI already; no EI with SVBK=2
    # Match 4117's non-pausing terminator for streams with D7's high bits set.
    a.emit(0xF0, 0xD7, 0xE6, 0xC0)
    a.jr(0x28, "nul_queue_end_ready")
    a.emit(0xAF, 0xEA, (STREAM_WRAM + 31 * 8) & 0xFF, (STREAM_WRAM + 31 * 8) >> 8)
    a.label("nul_queue_end_ready")
    a.emit(0xF1, 0xAF, 0xEA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8,
           0xEA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8,
           0xEA, PAGE_DRAWN & 0xFF, PAGE_DRAWN >> 8,
           0xEA, PAGE_BITMAP & 0xFF, PAGE_BITMAP >> 8)
    a.emit(0xEA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8,
           0xEA, PAGE_NAME_SEEN & 0xFF, PAGE_NAME_SEEN >> 8)
    a.select_wram_preserving_af(1)
    a.emit(0xFB, 0xC9)                                # EI only after SVBK=1
    a.label("ram_name_terminator")
    a.emit(0xF1)
    a.select_wram_preserving_af(1)
    a.emit(0xFB)
    a.emit(0xC3, 0x17, 0x41)
    a.label("native_terminator")
    a.emit(0xF1, 0xAF, 0xEA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8,
           0xEA, PAGE_CHECKED & 0xFF, PAGE_CHECKED >> 8,
           0xEA, PAGE_DRAWN & 0xFF, PAGE_DRAWN >> 8,
           0xEA, PAGE_BITMAP & 0xFF, PAGE_BITMAP >> 8)
    a.select_wram_preserving_af(1)
    a.emit(0xFB)
    a.emit(0xC3, 0x17, 0x41)

    # A page that begins with an approved dynamic token has no ordinary glyph
    # at which the 40B1 hook can select its renderer. Check its marker before
    # the stock handler expands the token; the build marks only known player
    # names, 05C0xx bank-9 labels, and numeric 0x06E8/0x06E4 forms. Keep the original
    # OR/PUSH/CALL sequence and return at its original POP AF/RST dispatch.
    a.label("control_entry")
    a.emit(0xF5, 0xF3)                                # PUSH AF; DI
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)
    a.emit(0xF1, 0xF5, 0xFE, 0x03)
    a.jr(0x28, "control_parameter")
    a.emit(0xFE, 0x06)
    a.jr(0x28, "control_dynamic")
    a.emit(0xFE, 0x05)
    a.jr(0x28, "control_dynamic")
    a.emit(0xFE, 0x04)  # Preserve AF; only approved dynamic controls change carry state.
    a.jr(0x20, "control_original")
    a.label("control_dynamic")
    a.emit(0xAF, 0xEA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8,
           0xEA, PAGE_NAME_SEEN & 0xFF, PAGE_NAME_SEEN >> 8)
    a.emit(0xC5, 0xD5, 0xE5)
    emit_far_call(a, MARKER_CHECK_ADDR, FONT_BANK)    # DI already; returns with DI
    a.emit(0xE1, 0xD1, 0xC1)
    a.emit(0xFA, PAGE_ACTIVE & 0xFF, PAGE_ACTIVE >> 8, 0xFE, 0x5A)
    a.jr(0x20, "control_name_original")
    a.emit(0x3E, 0x01, 0xEA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8)
    a.label("control_name_original")
    a.emit(0xF1, 0xB7, 0xF5)                          # POP AF; OR A; PUSH AF
    a.select_wram_preserving_af(1)
    a.emit(0xC4, 0x54, 0x41)                          # CALL NZ,4154 (still masked; tiny)
    a.emit(0x3E, VWF_WRAM_BANK, 0xE0, 0x70)
    a.emit(
           0xFA, PAGE_NAME_CONTROL & 0xFF, PAGE_NAME_CONTROL >> 8, 0xB7)
    a.jr(0x28, "control_name_resume")
    a.emit(0xFA, PEN & 0xFF, PEN >> 8,
           0xEA, PAGE_NAME_PEN & 0xFF, PAGE_NAME_PEN >> 8,
           0xFA, LINE & 0xFF, LINE >> 8,
           0xEA, PAGE_NAME_LINE & 0xFF, PAGE_NAME_LINE >> 8)
    a.label("control_name_resume")
    a.select_wram_preserving_af(1)
    a.emit(0xFB, 0xC3, 0x92, 0x40)                    # EI (SVBK=1); JP 4092
    a.label("control_original")
    a.emit(0xF1, 0xB7, 0xF5)                          # POP AF; OR A; PUSH AF
    a.select_wram_preserving_af(1)
    a.emit(0xC4, 0x54, 0x41, 0xFB, 0xC3, 0x92, 0x40)  # CALL NZ,4154; EI; JP 4092
    a.label("control_parameter")
    a.emit(0xC5, 0xD5, 0xE5)
    emit_far_call(a, MARKER_CHECK_ADDR, FONT_BANK)    # DI already; returns with DI
    a.emit(0xE1, 0xD1, 0xC1)
    a.abs(0xC3, "control_original")
    code = a.resolve()
    DISPATCH_LABELS = dict(a.labels)
    return code


def live_dispatch_routine(fixture_bank: int, fixture_ptr: int, fixture_end: int,
                          source_bank: int, source_ptr: int, source_term: int) -> bytes:
    """Use VWF only for the injected fixture; preserve the stock renderer everywhere else."""
    global DISPATCH_LABELS
    if (fixture_ptr >> 8) != ((fixture_end - 1) >> 8):
        raise ValueError("the VWF fixture must fit within one source-pointer page")
    if (source_ptr + 1) >> 8 != source_ptr >> 8:
        raise ValueError("the original string anchor must not cross a pointer page")
    a = Asm(DISPATCH_ADDR)

    # At 40B1, skip only the stock 16-column wrap for fixture text.
    a.label("wrap_entry")
    a.abs(0xCD, "is_fixture_text")
    a.jr(0x20, "wrap_vwf")
    a.emit(0xFA, 0x05, 0xC7, 0xB9, 0xD2, 0x06, 0x41, 0xC3, 0xB8, 0x40)
    a.label("wrap_vwf")
    a.emit(0xC3, 0xB8, 0x40)

    # At 40BB, draw fixture glyphs; otherwise replay the original LD HL,C748 and continue at 40BE.
    a.label("glyph_entry")
    a.emit(0xF5)  # Preserve the stock glyph-call result while inspecting the source pointer.
    a.abs(0xCD, "is_source_anchor")
    a.abs(0xCA, "dispatch_not_source_anchor")
    a.emit(0xF1)
    a.emit(0x3E, fixture_bank, 0xEA, 0x06, 0xC7,
           0x3E, fixture_ptr & 0xFF, 0xEA, 0x07, 0xC7,
           0x3E, fixture_ptr >> 8, 0xEA, 0x08, 0xC7,
           0xC3, 0x86, 0x40)  # Redirect once, then let the game decode the fixture stream itself.
    a.label("dispatch_not_source_anchor")
    a.emit(0xF1)
    a.emit(0xF5)
    a.label("check_fixture")
    a.abs(0xCD, "is_fixture_text")
    a.jr(0x28, "stock_glyph")
    a.emit(0xF1)
    a.emit(0xF3, 0xCD, 0xF7, 0x04, 0x00, 0x40, FONT_BANK, 0xFB,
           0x21, 0x05, 0xC7, 0x34, 0xC3, 0x86, 0x40)
    a.label("stock_glyph")
    a.emit(0xF1)
    a.emit(0x21, 0x48, 0xC7, 0xC3, 0xBE, 0x40)

    # Control code 0x02 enters this target through the bank-5 dispatch table.
    a.label("page_entry")
    a.emit(0xF5)
    a.abs(0xCD, "is_fixture_text")
    a.jr(0x28, "stock_page")
    a.emit(0xF1)
    a.emit(0xF5)
    emit_atomic_far_call(a, FLUSH_ADDR, FONT_BANK)
    a.emit(0xF1, 0xC9)
    a.label("stock_page")
    a.emit(0xF1)
    a.emit(0xC3, 0x32, 0x41)  # Keep the game's 0x02 -> 0x01 state transition for all native text.

    # Control code 0x00 shares 0x4132 with other engine paths. Flush only if this fixture
    # still has unflushed glyphs, then continue through the original terminator handler.
    a.label("term_entry")
    a.emit(0xF5)
    a.abs(0xCD, "is_fixture_text")
    a.jr(0x28, "native_terminator")
    a.emit(0xFA, 0x05, 0xC7, 0xB7)
    a.jr(0x28, "restore_source")
    emit_atomic_far_call(a, FLUSH_ADDR, FONT_BANK)
    a.label("restore_source")
    a.emit(0x3E, source_bank, 0xEA, 0x06, 0xC7,
           0x3E, source_term & 0xFF, 0xEA, 0x07, 0xC7,
           0x3E, source_term >> 8, 0xEA, 0x08, 0xC7)
    a.label("native_terminator")
    a.emit(0xF1)
    a.emit(0xC3, 0x17, 0x41)  # JP 4117, the original 0x00 handler

    # Called by all three entry points. C706 is the ROM bank; C707/C708 is the already-advanced text pointer.
    a.label("is_fixture_text")
    a.emit(0xFA, 0x06, 0xC7, 0xFE, fixture_bank)
    a.jr(0x20, "not_fixture")
    a.emit(0xFA, 0x08, 0xC7, 0xFE, fixture_ptr >> 8)
    a.jr(0x20, "not_fixture")
    a.emit(0xFA, 0x07, 0xC7, 0xFE, fixture_ptr & 0xFF)
    a.jr(0x38, "not_fixture")
    a.emit(0xFE, fixture_end & 0xFF)
    a.jr(0x30, "not_fixture")
    a.emit(0x3E, 0x01, 0xB7, 0xC9)
    a.label("not_fixture")
    a.emit(0xAF, 0xC9)

    a.label("is_source_anchor")
    a.emit(0xFA, 0x06, 0xC7, 0xFE, source_bank)
    a.jr(0x20, "not_source_anchor")
    a.emit(0xFA, 0x08, 0xC7, 0xFE, (source_ptr + 1) >> 8)
    a.jr(0x20, "not_source_anchor")
    a.emit(0xFA, 0x07, 0xC7, 0xFE, (source_ptr + 1) & 0xFF)
    a.jr(0x20, "not_source_anchor")
    a.emit(0x3E, 0x01, 0xB7, 0xC9)
    a.label("not_source_anchor")
    a.emit(0xAF, 0xC9)

    code = a.resolve()
    DISPATCH_LABELS = dict(a.labels)
    return code


def apply_name_entry_patch(rom: bytearray, source: bytes) -> tuple[int, set[int]]:
    """Give both name-keyboard pages Latin labels, ASCII key codes, and an English default name."""
    spec = importlib.util.spec_from_file_location("vwf_menu_data", ROOT / "script" / "menu.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load the verified name-entry patch data")
    menu_data = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(menu_data)
    selected = [(offset, old, new, label) for offset, old, new, label in menu_data.BYTES
                if "name-entry" in label or label.startswith("keyboard row")
                or label.startswith("girl default name")]
    codes = {code for offset, old, new, label in selected if label.startswith("name-entry key codes:")
             for code in new}
    for offset, old, new, label in selected:
        if source[offset:offset + len(old)] != old:
            raise SystemExit(f"name-entry patch source mismatch at {offset:#08X}: {label}")
        rom[offset:offset + len(new)] = new
    return len(selected), codes


def live_flush_routine() -> bytes:
    """Expand both glyph bitmaps and enqueue tile-copy/map records for one dialogue page."""
    global FLUSH_LABELS
    a = Asm(FLUSH_ADDR)

    def emit_screen_map_address() -> None:
        """Map one text tile at its screen column and live dialogue row."""
        # C741/C742 are the native textbox origin in BG-map rows/columns, as
        # used by bank-5 routine 4372. SCY is the camera position and cannot
        # tell us whether the box is above or below the scene.
        a.emit(0xC5, 0xD5, 0x79, 0xE6, 0x0F, 0x47, 0x79, 0xE6, 0x10, 0x57,
               0xFA, 0x42, 0xC7, 0xC6, 0x02, 0x80, 0xE6, 0x1F, 0x4F)
        a.emit(0x7A, 0xB7)
        a.jr(0x20, "bottom_line")
        a.emit(0xFA, 0x41, 0xC7, 0x3C)
        a.jr(0x18, "row_ready")
        a.label("bottom_line")
        a.emit(0xFA, 0x41, 0xC7, 0xC6, 0x03)
        a.label("row_ready")
        a.emit(0xE6, 0x1F, 0x47,
               0xE6, 0x07,
               0x87, 0x87, 0x87, 0x87, 0x87, 0x81, 0x22,
               0x78, 0xCB, 0x3F, 0xCB, 0x3F, 0xCB, 0x3F, 0xC6, 0x98, 0x22,
               0xD1, 0xC1)

    a.emit(0xF3, 0x11, 0x00, LINE_TILES >> 8, 0x0E, 0x00)
    a.label("top_tile")
    a.emit(0x79, 0x6F, 0x26, LINE_BITMAP >> 8, 0x06, 0x08)
    a.label("top_row")
    a.emit(0x7E, 0x12, 0x13, 0x12, 0x13, 0x7D, 0xC6, 0x10, 0x6F, 0x05)
    a.jr(0x20, "top_row")
    a.emit(0x0C, 0x79, 0xFE, 0x10)
    a.jr(0x20, "top_tile")
    a.emit(0x0E, 0x00)
    a.label("bottom_tile")
    a.emit(0x79, 0xC6, 0x80, 0x6F, 0x26, LINE_BITMAP >> 8, 0x06, 0x08)
    a.label("bottom_row")
    a.emit(0x7E, 0x12, 0x13, 0x12, 0x13, 0x7D, 0xC6, 0x10, 0x6F, 0x05)
    a.jr(0x20, "bottom_row")
    a.emit(0x0C, 0x79, 0xFE, 0x10)
    a.jr(0x20, "bottom_tile")
    a.emit(0x21, STREAM_WRAM & 0xFF, STREAM_WRAM >> 8, 0x11, 0x00, LINE_TILES >> 8, 0x0E, 0x00)
    a.label("queue")
    # Resolve this slot through the standard E0..EF/F1..FF dialogue tile table.
    a.emit(0xE5, 0xD5, 0x79, 0x6F, 0x26, 0x59, 0x7E)
    a.emit(0x47, 0xD1, 0xE1, 0x3E, 0x03, 0x22,
           0x78, 0xE6, 0x0F, 0xCB, 0x37, 0x22,
           0x78, 0xE6, 0xF0, 0xCB, 0x37, 0xC6, 0x80, 0x22,
           0x7B, 0x22, 0x7A, 0x22,
           0x79, 0xFE, 0x10)
    a.jr(0x38, "top_map")
    emit_screen_map_address()
    a.jr(0x18, "map_done")
    a.label("top_map")
    emit_screen_map_address()
    a.label("map_done")
    a.emit(0x78, 0x22)
    a.emit(0x7B, 0xC6, 0x10, 0x5F)
    a.jr(0x30, "source_ok")
    a.emit(0x14)
    a.label("source_ok")
    a.emit(0x0C, 0x79, 0xFE, 0x1F)
    a.abs(0xC2, "queue")
    a.emit(0x3E, 0x01, 0x77)                      # queue terminator -> state-8 wait
    a.emit(0x3E, STREAM_WRAM & 0xFF, 0xEA, 0x48, 0xC7,
           0x3E, STREAM_WRAM >> 8, 0xEA, 0x49, 0xC7,
           0xAF, 0xEA, 0x04, 0xC7, 0xEA, 0x05, 0xC7,
           0xEA, PEN & 0xFF, PEN >> 8, 0xEA, LINE & 0xFF, LINE >> 8,
           # The stock state-7 queue handler decrements C740 while FFB6 has
           # no direction bits. Start its delay at one so VWF records are
           # consumed promptly before a scrolled-room refresh can replace
           # the queue head.
           0x3E, 0x01, 0xEA, 0x40, 0xC7,
           0x3E, 0x07, 0xE0, 0xD4, 0xC9)
    code = a.resolve()
    FLUSH_LABELS = dict(a.labels)
    return code


def build() -> Path:
    global NAME_ENTRY_PATCH_COUNT
    source = SOURCE.read_bytes()
    wanted = "ef322f4160ceebd8da67758ebd73225190af6d23"
    actual = hashlib.sha1(source).hexdigest()
    if actual != wanted:
        raise SystemExit(f"Japanese source SHA-1 mismatch: {actual}")
    if len(source) != 0x200000:
        raise SystemExit("expected the 2 MiB Japanese source ROM")
    lookup, widths, widths_ascii, glyphs = font_tables()
    glyph_code = live_glyph_routine()
    glyph_labels = dict(ASM_LABELS)
    flush_code = live_flush_routine()
    measure_code = word_measure_helper()
    # Keep a final page break so the last fixture page flushes. The terminator dispatcher
    # ignores an empty buffer and restores the untouched Japanese string's end pointer.
    encoded_text = text_insert.encode("|".join(TEXT_PAGES) + "|") + b"\x00"
    source_ptr = 0x4000 + (SOURCE_TEXT_ADDR & 0x3FFF)
    text_end = source.find(b"\x00", SOURCE_TEXT_ADDR)
    if text_end < 0:
        raise SystemExit("the Japanese prologue string has no terminator")
    original_text_size = text_end - SOURCE_TEXT_ADDR + 1
    source_term_ptr = 0x4000 + (text_end & 0x3FFF)
    dispatch_code = live_dispatch_routine(FONT_BANK, TEXT_ADDR, TEXT_ADDR + len(encoded_text),
                                          SOURCE_TEXT_ADDR // 0x4000, source_ptr, source_term_ptr)
    if TEXT_ADDR + len(encoded_text) > LOOKUP_ADDR:
        raise SystemExit("live VWF fixture overlaps font lookup data")
    if len(glyph_code) > FLUSH_ADDR - ROUTINE_ADDR:
        raise SystemExit(f"glyph routine overlaps the page flush routine ({len(glyph_code)} bytes)")
    if FLUSH_ADDR + len(flush_code) > TEXT_ADDR:
        raise SystemExit(f"page flush routine overlaps VWF data ({len(flush_code)} bytes)")
    if len(measure_code) > 0x4000 - 0x3F1F:
        raise SystemExit(f"word-measure helper exceeds its fixed-bank code cave ({len(measure_code)} bytes)")
    if any(source[0x3F1F:0x4000]):
        raise SystemExit("fixed-bank word-helper code cave is not blank in the Japanese dump")
    dispatch_file = 5 * 0x4000 + (DISPATCH_ADDR - 0x4000)
    if any(source[dispatch_file:0x18000]):
        raise SystemExit("bank-5 dispatch code cave is not blank in the Japanese dump")
    if len(glyphs) > 0x1000:
        raise SystemExit("VWF ROM data exceeds its reserved bank-0x80 layout")
    rom = bytearray(source + bytes(0x200000))
    rom[0x148] = 0x07
    NAME_ENTRY_PATCH_COUNT, name_input_codes = apply_name_entry_patch(rom, source)
    unmapped_name_codes = [code for code in sorted(name_input_codes)
                           if code != 0xA1 and (not 0x20 <= code < 0x7F or
                                               lookup[code - 0x20] == 0xFF)]
    if unmapped_name_codes:
        raise SystemExit("name-entry codes missing VWF glyphs: " +
                         ", ".join(f"{code:02X}" for code in unmapped_name_codes))
    bank_base = FONT_BANK * 0x4000
    rom[bank_base:bank_base + len(glyph_code)] = glyph_code
    rom[bank_base + FLUSH_ADDR - 0x4000:bank_base + FLUSH_ADDR - 0x4000 + len(flush_code)] = flush_code
    rom[bank_base + LOOKUP_ADDR - 0x4000:bank_base + LOOKUP_ADDR - 0x4000 + len(lookup)] = lookup
    rom[bank_base + WIDTH_ADDR - 0x4000:bank_base + WIDTH_ADDR - 0x4000 + len(widths)] = widths
    rom[bank_base + FONT_ADDR - 0x4000:bank_base + FONT_ADDR - 0x4000 + len(glyphs)] = glyphs
    standard_tile_ids = bytes(range(0xE0, 0xF0)) + bytes(range(0xF1, 0x100))
    rom[bank_base + STANDARD_TILE_IDS_ADDR - 0x4000:
        bank_base + STANDARD_TILE_IDS_ADDR - 0x4000 + len(standard_tile_ids)] = standard_tile_ids
    rom[0x3F1F:0x3F1F + len(measure_code)] = measure_code
    if FULL_WIDTH_ASCII_ADDR + len(widths_ascii) > STANDARD_TILE_IDS_ADDR:
        raise SystemExit("ASCII width table overlaps standard tile IDs")
    rom[bank_base + FULL_WIDTH_ASCII_ADDR - 0x4000:
        bank_base + FULL_WIDTH_ASCII_ADDR - 0x4000 + len(widths_ascii)] = widths_ascii
    rom[dispatch_file:dispatch_file + len(dispatch_code)] = dispatch_code
    rom[bank_base + TEXT_ADDR - 0x4000:bank_base + TEXT_ADDR - 0x4000 + len(encoded_text)] = encoded_text

    # Selectively bypass the stock 16-column compare only for the injected fixture.
    wrap_file = 5 * 0x4000 + (0x40B1 - 0x4000)
    wrap_target = DISPATCH_ADDR + DISPATCH_LABELS["wrap_entry"]
    rom[wrap_file:wrap_file + 7] = bytes((0xC3, wrap_target & 0xFF, wrap_target >> 8, 0, 0, 0, 0))
    # Keep the stock queue builder for every source except the injected fixture.
    glyph_hook = 5 * 0x4000 + (0x40BB - 0x4000)
    glyph_target = DISPATCH_ADDR + DISPATCH_LABELS["glyph_entry"]
    rom[glyph_hook:glyph_hook + 3] = bytes((0xC3, glyph_target & 0xFF, glyph_target >> 8))
    # Redirect only the 0x02 page-break and 0x00 terminator table entries. Do not patch 0x4132:
    # it is shared with the stock terminator path and caused a blank extra page.
    page_table_file = 5 * 0x4000 + (0x4098 - 0x4000)
    page_target = DISPATCH_ADDR + DISPATCH_LABELS["page_entry"]
    rom[page_table_file:page_table_file + 2] = page_target.to_bytes(2, "little")
    terminator_table_file = 5 * 0x4000 + (0x4094 - 0x4000)
    terminator_target = DISPATCH_ADDR + DISPATCH_LABELS["term_entry"]
    rom[terminator_table_file:terminator_table_file + 2] = terminator_target.to_bytes(2, "little")
    # Keep the stock executor ROM bank untouched. VWF tile sources are in WRAM, so they
    # do not need a global bank change; native dialogue still reads its stock ROM bank.
    checksum(rom)
    OUT.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(rom)
    (OUT / "rom_vwf_live.json").write_text(json.dumps({
        "source_sha1": actual, "output_sha1": hashlib.sha1(rom).hexdigest(),
        "name_entry_patch_records": NAME_ENTRY_PATCH_COUNT,
        "name_input_codes": sorted(name_input_codes),
        "glyph_hook": f"bank5:40BB -> bank5:{glyph_target:04X} (fixture only; native fallback)",
        "wrap_hook": f"bank5:40B1 -> bank5:{wrap_target:04X} (fixture only; native fallback)",
        "page_hook": f"bank5:control-02 -> bank5:{page_target:04X} (fixture only; native fallback)",
        "terminator_hook": f"bank5:control-00 -> bank5:{terminator_target:04X} (flush pending fixture glyphs only)",
        "source_text_addr": f"{SOURCE_TEXT_ADDR:06X}", "fixture_rom_addr": f"bank{FONT_BANK:02X}:{TEXT_ADDR:04X}",
        "original_source_bytes_preserved": True, "test_text": TEXT,
        "test_pages": list(TEXT_PAGES), "wrapped_lines": [wrapped_lines(text=page) for page in TEXT_PAGES],
        "glyph_routine_bytes": len(glyph_code),
        "page_flush_bytes": len(flush_code), "word_measure_bytes": len(measure_code), "font_bytes": len(glyphs),
        "lookup_bytes": len(lookup), "width_bytes": len(widths),
    }, indent=2), encoding="utf-8")
    return OUTPUT


def build_full_translated(english_path: Path, output_path: Path) -> dict[str, object]:
    """Install selective VWF rendering into a complete 2 MiB translation build."""
    global MARKER_LABELS, DISPATCH_LABELS
    source = SOURCE.read_bytes()
    wanted = "ef322f4160ceebd8da67758ebd73225190af6d23"
    actual = hashlib.sha1(source).hexdigest()
    if actual != wanted:
        raise SystemExit(f"Japanese source SHA-1 mismatch: {actual}")
    english = english_path.read_bytes()
    if len(source) != 0x200000 or len(english) != 0x200000:
        raise SystemExit("full VWF build expects both Japanese source and English base to be 2 MiB")
    lookup, widths, widths_ascii, glyphs = font_tables()
    glyph_code = live_glyph_routine(WORD_MEASURE_ADDR, PAGE_BITMAP)
    flush_code = live_flush_routine()
    measure_code = full_word_measure_helper()
    marker_code = marker_check_routine(expanded_bank=EXPANDED_DIALOGUE_BANK)
    marker_stub = marker_read_stub()
    dispatch_code = full_dispatch_routine()
    copy_wrapper = display_copy_wram_wrapper()
    ram_init = ram_init_routine()
    if len(glyph_code) > FLUSH_ADDR - ROUTINE_ADDR:
        raise SystemExit(f"glyph routine overlaps page flush code ({len(glyph_code)} bytes)")
    if FLUSH_ADDR + len(flush_code) > 0x4800:
        raise SystemExit(f"page flush code overlaps the eligibility reader ({len(flush_code)} bytes)")
    if MARKER_CHECK_ADDR + len(marker_code) > TEXT_ADDR:
        raise SystemExit(f"eligibility reader overlaps VWF data ({len(marker_code)} bytes)")
    if WORD_MEASURE_ADDR + len(measure_code) > 0x0100:
        raise SystemExit(f"word-measure helper runs into the cartridge header ({len(measure_code)} bytes)")
    if len(marker_stub) > 0x4000 - MARKER_READ_ADDR:
        raise SystemExit("fixed-bank marker read stub extends past the bank")
    if COPY_WRAPPER_ADDR + len(copy_wrapper) > 0x8000:
        raise SystemExit("WRAM-aware display-copy wrapper exceeds bank 1")
    if len(glyphs) > 0x1000:
        raise SystemExit("VWF font data exceeds its bank-0x80 reservation")

    dispatch_file = 5 * 0x4000 + (DISPATCH_ADDR - 0x4000)
    hook_sites = {
        "wrap": 5 * 0x4000 + (0x40B1 - 0x4000),
        "glyph": 5 * 0x4000 + (0x40BB - 0x4000),
        "control": 5 * 0x4000 + (0x408D - 0x4000),
        "page": 5 * 0x4000 + (0x4098 - 0x4000),
        "term": 5 * 0x4000 + (0x4094 - 0x4000),
    }
    if dispatch_file + len(dispatch_code) > 0x17E00:
        raise SystemExit("VWF dispatch overlaps reserved personality-label region")
    if any(source[dispatch_file:dispatch_file + len(dispatch_code)]) or any(english[dispatch_file:dispatch_file + len(dispatch_code)]):
        raise SystemExit("bank-5 VWF dispatch code cave is not blank in the full English build")
    if any(source[WORD_MEASURE_ADDR:0x0100]) or any(source[MARKER_READ_ADDR:MARKER_READ_ADDR + 24]):
        raise SystemExit("fixed-bank VWF helper code caves are not blank in the Japanese dump")
    if any(english[WORD_MEASURE_ADDR:0x0100]) or any(english[MARKER_READ_ADDR:MARKER_READ_ADDR + 24]):
        raise SystemExit("fixed-bank VWF helper code caves are occupied in the English build")
    if (source[COPY_CALL_SITE:COPY_CALL_SITE + 3] != bytes.fromhex("CD F8 15") or
            english[COPY_CALL_SITE:COPY_CALL_SITE + 3] != bytes.fromhex("CD F8 15")):
        raise SystemExit("display-list copy callsite changed before WRAM-safe integration")
    if any(source[COPY_WRAPPER_ADDR:COPY_WRAPPER_ADDR + len(copy_wrapper)]) or any(
            english[COPY_WRAPPER_ADDR:COPY_WRAPPER_ADDR + len(copy_wrapper)]):
        raise SystemExit("WRAM-aware display-copy wrapper cave is occupied")
    if COPY_WRAPPER_ADDR + len(copy_wrapper) > RAM_INIT_ADDR:
        raise SystemExit("display-copy wrapper overlaps the renderer RAM init")
    for image in (source, english):
        if (image[RAM_INIT_CALL_SITE:RAM_INIT_CALL_SITE + 3] != bytes.fromhex("CD 50 06") or
                any(image[RAM_INIT_ADDR:RAM_INIT_ADDR + len(ram_init)])):
            raise SystemExit("boot RAM fill or the renderer RAM init cave changed")
    for at, count, label in ((hook_sites["wrap"], 7, "wrap hook"),
                             (hook_sites["glyph"], 3, "glyph hook"),
                             (hook_sites["control"], 3, "control hook"),
                             (hook_sites["page"], 2, "page dispatch"),
                             (hook_sites["term"], 2, "terminator dispatch")):
        if english[at:at + count] != source[at:at + count]:
            raise SystemExit(f"{label} changed before VWF integration at {at:#08X}")

    rom = bytearray(english + bytes(0x200000))
    rom[0x148] = 0x07  # 4 MiB, one additional 2 MiB extension for code, font and source-page bitmap.
    rom[COPY_CALL_SITE:COPY_CALL_SITE + 3] = bytes((0xCD, COPY_WRAPPER_ADDR & 0xFF,
                                                    COPY_WRAPPER_ADDR >> 8))
    import menu_names
    menu_tables = font_tables(font.MENU)
    full_names = menu_names.apply(rom, source, menu_tables)
    rom[COPY_WRAPPER_ADDR:COPY_WRAPPER_ADDR + len(copy_wrapper)] = copy_wrapper
    rom[RAM_INIT_ADDR:RAM_INIT_ADDR + len(ram_init)] = ram_init
    rom[RAM_INIT_CALL_SITE:RAM_INIT_CALL_SITE + 3] = bytes((0xCD, RAM_INIT_ADDR & 0xFF, RAM_INIT_ADDR >> 8))
    marker_bits, text_stats = prepare_full_translation(rom, source)
    if text_stats["base_differences"]:
        raise SystemExit(
            f"{text_stats['base_differences']} translation row(s) differ from the completed English build "
            "without a fixed-layout or intentional-overlap classification: "
            f"{', '.join(text_stats['base_difference_addresses'])}"
        )
    name_entry_rows, name_codes = apply_name_entry_patch(rom, source)
    unmapped_name_codes = [code for code in sorted(name_codes)
                           if code != 0xA1 and (not 0x20 <= code < 0x7F or
                                               lookup[code - 0x20] == 0xFF)]
    if unmapped_name_codes:
        raise SystemExit("name-entry codes missing VWF glyphs: " +
                         ", ".join(f"{code:02X}" for code in unmapped_name_codes))
    if lookup[ord(",") - 0x20] != lookup[0x2E - 0x20]:
        raise SystemExit("name keyboard comma and game text comma do not share the comma glyph")
    if widths_ascii[0x2E - 0x20] != widths[json.loads((OUT / "font.json").read_text(encoding="utf-8"))["charset"].index(",")]:
        raise SystemExit("game text comma advance does not match its font glyph")

    font_bank_file = FONT_BANK * 0x4000
    rom[font_bank_file:font_bank_file + len(glyph_code)] = glyph_code
    rom[font_bank_file + FLUSH_ADDR - 0x4000:font_bank_file + FLUSH_ADDR - 0x4000 + len(flush_code)] = flush_code
    rom[font_bank_file + MARKER_CHECK_ADDR - 0x4000:
        font_bank_file + MARKER_CHECK_ADDR - 0x4000 + len(marker_code)] = marker_code
    rom[font_bank_file + LOOKUP_ADDR - 0x4000:font_bank_file + LOOKUP_ADDR - 0x4000 + len(lookup)] = lookup
    rom[font_bank_file + WIDTH_ADDR - 0x4000:font_bank_file + WIDTH_ADDR - 0x4000 + len(widths)] = widths
    rom[font_bank_file + FULL_WIDTH_ASCII_ADDR - 0x4000:
        font_bank_file + FULL_WIDTH_ASCII_ADDR - 0x4000 + len(widths_ascii)] = widths_ascii
    rom[font_bank_file + FONT_ADDR - 0x4000:font_bank_file + FONT_ADDR - 0x4000 + len(glyphs)] = glyphs
    standard_tile_ids = bytes(range(0xE0, 0xF0)) + bytes(range(0xF1, 0x100))
    rom[font_bank_file + STANDARD_TILE_IDS_ADDR - 0x4000:
        font_bank_file + STANDARD_TILE_IDS_ADDR - 0x4000 + len(standard_tile_ids)] = standard_tile_ids
    rom[WORD_MEASURE_ADDR:WORD_MEASURE_ADDR + len(measure_code)] = measure_code
    rom[MARKER_READ_ADDR:MARKER_READ_ADDR + len(marker_stub)] = marker_stub
    rom[dispatch_file:dispatch_file + len(dispatch_code)] = dispatch_code
    rom[MARKER_BASE:MARKER_BASE + len(marker_bits)] = marker_bits

    wrap_target = DISPATCH_ADDR + DISPATCH_LABELS["wrap_entry"]
    rom[hook_sites["wrap"]:hook_sites["wrap"] + 7] = bytes((0xC3, wrap_target & 0xFF,
                                                            wrap_target >> 8, 0, 0, 0, 0))
    glyph_target = DISPATCH_ADDR + DISPATCH_LABELS["glyph_entry"]
    rom[hook_sites["glyph"]:hook_sites["glyph"] + 3] = bytes((0xC3, glyph_target & 0xFF,
                                                              glyph_target >> 8))
    control_target = DISPATCH_ADDR + DISPATCH_LABELS["control_entry"]
    rom[hook_sites["control"]:hook_sites["control"] + 3] = bytes(
        (0xC3, control_target & 0xFF, control_target >> 8))
    page_target = DISPATCH_ADDR + DISPATCH_LABELS["page_entry"]
    rom[hook_sites["page"]:hook_sites["page"] + 2] = page_target.to_bytes(2, "little")
    term_target = DISPATCH_ADDR + DISPATCH_LABELS["term_entry"]
    rom[hook_sites["term"]:hook_sites["term"] + 2] = term_target.to_bytes(2, "little")
    import floor_item_vwf
    floor_item_vwf.apply(rom, source, golden_tiles)
    import vwf_expanded
    expanded_dialogue = vwf_expanded.apply(rom, source)
    import menu_text
    menu_strings = menu_text.apply(rom, menu_tables)
    import menu_case
    menu_case.mark(rom, MARKER_BASE)
    menu_letters = menu_case.apply(rom)
    menu_text.shrink_sheet(rom, menu_tables, text_insert.ENGLISH)
    import label_tiles
    menu_labels = label_tiles.apply(rom, menu_tables)
    import title_screen
    title = title_screen.apply(rom, source)
    import battle_words
    words = battle_words.apply(rom, source)
    import story_card
    card = story_card.apply(rom, source)
    import opening_credits
    credits = opening_credits.apply(rom, source)
    checksum(rom)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(rom)
    report = {
        "japanese_source_sha1": actual,
        "english_base_sha1": hashlib.sha1(english).hexdigest(),
        "vwf_output_sha1": hashlib.sha1(rom).hexdigest(),
        "output_size": len(rom), "renderer": "selective full-corpus VWF with native fallback",
        "expanded_dialogue": expanded_dialogue, "menu_text": menu_strings, "menu_labels": menu_labels, "menu_case": menu_letters,
        "menu_names": full_names, "title_screen": title, "battle_words": words, "story_card": card,
        "opening_credits": credits,
        "font_glyphs": len(widths), "name_entry_patch_records_confirmed": name_entry_rows,
        "name_input_codes": sorted(name_codes), "text_processing": text_stats,
        "marker_bitmap": {"offset": f"{MARKER_BASE:06X}", "bytes": len(marker_bits),
                          "marked_bytes": sum(byte.bit_count() for byte in marker_bits)},
        "wrap_hook": f"bank5:40B1 -> bank5:{wrap_target:04X}",
        "glyph_hook": f"bank5:40BB -> bank5:{glyph_target:04X}",
        "page_hook": f"bank5:control-02 -> bank5:{page_target:04X}",
        "terminator_hook": f"bank5:control-00 -> bank5:{term_target:04X}",
        "marker_reader_bytes": len(marker_code), "fixed_marker_stub_bytes": len(marker_stub),
        "glyph_routine_bytes": len(glyph_code), "flush_routine_bytes": len(flush_code),
        "word_measure_bytes": len(measure_code),
    }
    report_path = output_path.with_suffix(".json")
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(build())
