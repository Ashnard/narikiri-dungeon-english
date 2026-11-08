"""asm_blitter.py: the VWF renderer, split the way the engine itself is split.

The engine draws a text page in two passes, and the blitter has to follow that split because VBlank has no headroom:

  * **builder** (`bank5:4086`, runs during the frame): fetches each character and emits display-list records.
    The composition - the variable-width maths - belongs here: it is WRAM-only work and the frame is free.
  * **executor** (`bank0:15F8`, runs at the very end of VBlank): copies 16 bytes per record and then the engine
    writes the map cell. Its own copy plus that map write is *all* that fits, so the executor's replacement must do
    exactly the same amount of work: one 16-byte copy, never a blit.

Hooks:

    0x4086  CALL 0x163D          ->  CALL 0x3FA0   (compose stub: fetch, compose, return the character)
    0x15F8  LD A,2A / LD (2100),A ->  JP 0x3F1F     (entry stub: select bank 0x80, enter the executor)

Bank-0 segments (each in its own free run - they are not adjacent):

    0x3F1F  8 B   entry stub: select bank 0x80, jump to the executor
    0x3F7F 29 B   copy stub: select 0x2A, copy 16 bytes HL->DE, restore 0x80; then the tail: select bank 1,
                  pop the caller's registers, return
    0x3FA0        compose stub: fetch the character, select 0x80, compose, restore bank 5

ROM bank 0x80:

    0x4000  executor (parse, pick the tile to copy, expand, copy)
    0x4100  compose  (bitmap, pen, advance)
    0x4300  advances, 256 bytes indexed by character code
    0x4400  glyph bitmaps, 256 x 8 bytes indexed by code*8

WRAM (pages verified untouched across prologue / room / battle by work/vwf/budget.py):

    0xD300..0xD37F  line 0 bitmap, 16 bytes per row x 8 rows, bit 7 = leftmost pixel
    0xD380..0xD3FF  line 1 bitmap
    0xD400 / 0xD401 pen per line (pixels)
    0xD418 / 0xD419 next tile to copy, per line
    0xD402..0xD411  the tile being expanded (16 bytes, 2bpp, both planes equal - the game's own convention)
    0xD412          glyph code          0xD414 line    0xD415 column
    0xD416          pen & 7             0xD417 row     0xD41A tile index
    0xD41C / 0xD41D destination

    python -X utf8 tools/asm_blitter.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "vwf"

EXEC_BASE = 0x7AE2         # bank 6, its 1310-byte zero tail: the executor fits and the ROM stays 2 MB
EXEC_BANK = 6              # (the release is an IPS patch, which cannot grow the file - no new banks)
COMPOSE_BASE = 0x7AF5     # bank 5, CPU address: its 1291-byte free run - no bank switch, no interrupt hazard
ADV_BASE = 0x7C00         # bank 5: advances, indexed by code - 0x20
GLYPH_BASE = 0x7C60       # bank 5: glyphs, indexed by (code - 0x20) * 8
ADVANCE_BASE = 0x7F60     # bank 5: the pen-driven cell advance, after the glyph table
STUB = 0x3F1F
COPY_STUB = 0x3F7F
TAIL_STUB = 0x3F92
COMPOSE_STUB = 0x3FA0

BMP0 = 0xD300
PEN = 0xD400
TILE = 0xD402
CODE = 0xD412
LINE = 0xD414
COL = 0xD415
SHIFT = 0xD416
ROW = 0xD417
NEXT = 0xD418
TILEIDX = 0xD41A
DEST = 0xD41C
SLOTINFO = 0xD500      # 256 bytes: (line << 4) | column for every tile slot the composer has filled
SLOTINFO_HI = 0xD5
LASTCELL = 0xD41E      # the bitmap cell the pen was in, per line

SRC_LO, SRC_N = 0x5B, 4          # source high byte 0x5B..0x5E covers codes 0x20..0x7E


class Asm:
    def __init__(self, base: int):
        self.base = base
        self.code = bytearray()
        self.labels: dict[str, int] = {}
        self.fixups: list[tuple[int, str, str, int, int]] = []
        self.listing: list[tuple[int, str, str]] = []

    def label(self, name: str) -> None:
        self.labels[name] = self.base + len(self.code)
        self.listing.append((self.base + len(self.code), f"{name}:", ""))

    def emit(self, text: str, *bs: int) -> None:
        self.listing.append((self.base + len(self.code), text, " ".join(f"{b:02X}" for b in bs)))
        self.code.extend(bs)

    def jr(self, text: str, op: int, target: str) -> None:
        self.listing.append((self.base + len(self.code), text, ""))
        self.code.extend((op, 0x00))
        self.fixups.append((len(self.code) - 1, target, "rel", self.base + len(self.code), op))

    def jp(self, text: str, op: int, target: str) -> None:
        self.listing.append((self.base + len(self.code), text, ""))
        self.code.extend((op, 0x00, 0x00))
        self.fixups.append((len(self.code) - 2, target, "abs", 0, op))

    def jp_abs(self, text: str, op: int, addr: int) -> None:
        self.emit(text, op, addr & 0xFF, addr >> 8)

    def call(self, target: str) -> None:
        self.jp(f"call {target}", 0xCD, target)

    def call_abs(self, text: str, addr: int) -> None:
        self.jp_abs(text, 0xCD, addr)

    def resolve(self) -> None:
        for pos, target, kind, at, op in self.fixups:
            if self.code[pos - 1] != op:
                raise AssertionError(f"{target}: opcode byte was overwritten")
            value = self.labels[target]
            if kind == "rel":
                delta = value - at
                if not -128 <= delta <= 127:
                    raise ValueError(f"{target}: jr out of range ({delta})")
                self.code[pos] = delta & 0xFF
            else:
                self.code[pos] = value & 0xFF
                self.code[pos + 1] = (value >> 8) & 0xFF

    def bytes(self) -> bytes:
        self.resolve()
        return bytes(self.code)


def build_executor() -> Asm:
    """bank 0x80: replacement for the display-list executor. Copies one tile per record, like the original."""
    a = Asm(EXEC_BASE)
    a.emit("push af", 0xF5)
    a.emit("push bc", 0xC5)
    a.emit("push de", 0xD5)
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld [0xD41C],a", 0xEA, DEST & 0xFF, DEST >> 8)
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld [0xD41D],a", 0xEA, (DEST + 1) & 0xFF, DEST >> 8)
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld c,a", 0x4F)
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld b,a", 0x47)
    a.emit("push hl", 0xE5)                     # the list pointer; popped by the tail

    a.emit("ld a,b", 0x78)
    a.emit("sub 0x5B", 0xD6, SRC_LO)
    a.emit("cp 4", 0xFE, SRC_N)
    a.jp("jp nc,plain", 0xD2, "plain")

    # The slot the record points at identifies which bitmap column this record carries - the composer left that
    # in SLOTINFO, so the executor does not need to know the window's tile base. Copy to the record's own
    # destination: one 16-byte copy, exactly the engine's VBlank cost.
    a.emit("ld a,[0xD41D]", 0xFA, (DEST + 1) & 0xFF, DEST >> 8)
    a.emit("sub 0x80", 0xD6, 0x80)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("ld h,a", 0x67)
    a.emit("ld a,[0xD41C]", 0xFA, DEST & 0xFF, DEST >> 8)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("and 0x0F", 0xE6, 0x0F)
    a.emit("or h", 0xB4)                        # A = slot
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,SLOTINFO_HI", 0x26, SLOTINFO_HI)
    a.emit("ld a,[hl]", 0x7E)                   # (line << 4) | column
    a.emit("ld b,a", 0x47)
    a.emit("and 0x0F", 0xE6, 0x0F)
    a.emit("ld [0xD41A],a", 0xEA, TILEIDX & 0xFF, TILEIDX >> 8)
    a.emit("ld a,b", 0x78)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("and 0x0F", 0xE6, 0x0F)
    a.emit("ld [0xD414],a", 0xEA, LINE & 0xFF, LINE >> 8)
    a.call("expand")
    a.emit("ld a,[0xD41C]", 0xFA, DEST & 0xFF, DEST >> 8)
    a.emit("ld e,a", 0x5F)
    a.emit("ld a,[0xD41D]", 0xFA, (DEST + 1) & 0xFF, DEST >> 8)
    a.emit("ld d,a", 0x57)
    a.emit("ld hl,0xD402", 0x21, TILE & 0xFF, TILE >> 8)
    a.call_abs("call copy16", COPY_STUB)
    a.jp_abs("jp tail", 0xC3, TAIL_STUB)

    # ---- not a glyph: copy straight from the original source
    a.label("plain")
    a.emit("ld h,b", 0x60)
    a.emit("ld l,c", 0x69)
    a.emit("ld a,[0xD41C]", 0xFA, DEST & 0xFF, DEST >> 8)
    a.emit("ld e,a", 0x5F)
    a.emit("ld a,[0xD41D]", 0xFA, (DEST + 1) & 0xFF, DEST >> 8)
    a.emit("ld d,a", 0x57)
    a.call_abs("call copy16c", COPY_STUB)

    a.label("handover")
    a.jp_abs("jp tail", 0xC3, TAIL_STUB)

    # ---- on the line's last character, point the map cells past the text at the blank tile.
    # One byte each, and it is what makes the previous page's tiles unreachable without touching VRAM tiles.
    a.label("tail_cells")
    a.emit("ld hl,0xD400", 0x21, PEN & 0xFF, PEN >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.emit("ld a,[hl]", 0x7E)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("inc a", 0x3C)                       # first cell that has no text
    a.emit("cp 15", 0xFE, 0x0F)
    a.jp("jp nc,handover", 0xD2, "handover")
    a.emit("ld c,a", 0x4F)
    a.emit("ld hl,0x99C0", 0x21, 0xC0, 0x99)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr z,tc_ready", 0x28, "tc_ready")
    a.emit("ld hl,0x9A00", 0x21, 0x00, 0x9A)
    a.label("tc_ready")
    a.emit("ld a,c", 0x79)
    a.emit("add a,2", 0xC6, 0x02)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.label("tc_loop")
    a.emit("ld [hl],0", 0x36, 0x00)
    a.emit("inc hl", 0x23)
    a.emit("inc c", 0x0C)
    a.emit("ld a,c", 0x79)
    a.emit("cp 15", 0xFE, 0x0F)
    a.jr("jr c,tc_loop", 0x38, "tc_loop")
    a.jp_abs("jp tail", 0xC3, TAIL_STUB)

    # ---- DE = VRAM address of tile (base + TILEIDX)
    a.label("tile_addr")
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("or a", 0xB7)
    a.emit("ld a,0xE0", 0x3E, 0xE0)
    a.jr("jr z,tile_base", 0x28, "tile_base")
    a.emit("ld a,0xF0", 0x3E, 0xF0)
    a.label("tile_base")
    a.emit("ld b,a", 0x47)
    a.emit("ld a,[0xD41A]", 0xFA, TILEIDX & 0xFF, TILEIDX >> 8)
    a.emit("add a,b", 0x80)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("ld b,a", 0x47)
    a.emit("and 0x0F", 0xE6, 0x0F)
    a.emit("add a,0x80", 0xC6, 0x80)
    a.emit("ld d,a", 0x57)
    a.emit("ld a,b", 0x78)
    a.emit("and 0xF0", 0xE6, 0xF0)
    a.emit("ld e,a", 0x5F)
    a.emit("ret", 0xC9)

    # ---- expand tile TILEIDX into the 16-byte TILE buffer
    a.label("expand")
    a.emit("ld a,[0xD41A]", 0xFA, TILEIDX & 0xFF, TILEIDX >> 8)
    a.emit("ld l,a", 0x6F)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr z,exp_l0", 0x28, "exp_l0")
    a.emit("ld a,l", 0x7D)
    a.emit("add a,0x80", 0xC6, 0x80)
    a.emit("ld l,a", 0x6F)
    a.label("exp_l0")
    a.emit("ld a,l", 0x7D)
    a.emit("add a,BMP0 & 0xFF", 0xC6, BMP0 & 0xFF)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0xD3", 0x26, BMP0 >> 8)
    a.emit("ld de,0xD402", 0x11, TILE & 0xFF, TILE >> 8)
    a.emit("ld b,8", 0x06, 0x08)
    a.label("exp_loop")
    a.emit("ld a,[hl]", 0x7E)
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("ld a,l", 0x7D)
    a.emit("add a,16", 0xC6, 0x10)
    a.emit("ld l,a", 0x6F)
    a.jr("jr nc,exp_cont", 0x30, "exp_cont")
    a.emit("inc h", 0x24)
    a.label("exp_cont")
    a.emit("dec b", 0x05)
    a.jr("jr nz,exp_loop", 0x20, "exp_loop")
    a.emit("ret", 0xC9)
    return a


def build_compose() -> Asm:
    """bank 0x80: the variable-width composition. Called from the builder, during the frame. A = character."""
    a = Asm(COMPOSE_BASE)
    # This replaces the builder's `CALL 0x163D`, so it must do that fetch itself - and only then save HL,
    # which the fetch advances (that is how the builder's stream pointer moves on).
    a.emit("call 0x163D", 0xCD, 0x3D, 0x16)
    # the caller is the builder, which keeps its stream pointer in HL: everything is preserved
    a.emit("push af", 0xF5)
    a.emit("push bc", 0xC5)
    a.emit("push de", 0xD5)
    a.emit("push hl", 0xE5)
    a.emit("cp 0x20", 0xFE, 0x20)
    a.jr("jr c,c_done", 0x38, "c_done")              # control codes are not glyphs
    a.emit("cp 0x80", 0xFE, 0x80)
    a.jr("jr c,c_inrange", 0x38, "c_inrange")
    a.emit("ld a,0x2E", 0x3E, 0x2E)                  # 0xA1 is the full stop 。: draw it as '.'
    a.label("c_inrange")
    a.emit("sub 0x20", 0xD6, 0x20)
    a.emit("ld [0xD412],a", 0xEA, CODE & 0xFF, CODE >> 8)

    # Line and column come from the engine's own counters: 0xC704 is the row (the line) and 0xC705 the column.
    # Column 0x10 is the overflow character - the engine draws it at the end of a line and then redraws it at the
    # head of the next one, so composing it here would double it.
    a.emit("ld a,[0xC705]", 0xFA, 0x05, 0xC7)
    a.emit("cp 16", 0xFE, 0x10)
    a.jp("jp nc,c_done", 0xD2, "c_done")
    a.emit("ld [0xD415],a", 0xEA, COL & 0xFF, COL >> 8)
    a.emit("ld a,[0xC704]", 0xFA, 0x04, 0xC7)
    a.emit("and 0x01", 0xE6, 0x01)
    a.emit("ld [0xD414],a", 0xEA, LINE & 0xFF, LINE >> 8)

    # remember which bitmap column this slot carries, so the executor can find it later whatever the window's
    # tile base is (0xE0 in the prologue, 0xDB in the battle box)
    a.emit("ld a,[0xC700]", 0xFA, 0x00, 0xC7)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,SLOTINFO_HI", 0x26, SLOTINFO_HI)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("ld b,a", 0x47)
    a.emit("ld a,[0xD415]", 0xFA, COL & 0xFF, COL >> 8)
    a.emit("or b", 0xB0)
    a.emit("ld [hl],a", 0x77)

    a.emit("ld a,[0xD415]", 0xFA, COL & 0xFF, COL >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr nz,c_pen_ok", 0x20, "c_pen_ok")

    # a new line: pen, the cell the pen is in, and a clean bitmap
    a.emit("ld hl,0xD400", 0x21, PEN & 0xFF, PEN >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.emit("ld [hl],0", 0x36, 0x00)
    a.emit("ld hl,0xD41E", 0x21, LASTCELL & 0xFF, LASTCELL >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.emit("ld [hl],0", 0x36, 0x00)
    a.emit("ld hl,0xD300", 0x21, BMP0 & 0xFF, BMP0 >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr z,c_clear", 0x28, "c_clear")
    a.emit("ld hl,0xD380", 0x21, (BMP0 + 0x80) & 0xFF, (BMP0 + 0x80) >> 8)
    a.label("c_clear")
    a.emit("xor a", 0xAF)
    a.emit("ld b,128", 0x06, 0x80)
    a.label("c_clearloop")
    a.emit("ld [hl+],a", 0x22)
    a.emit("dec b", 0x05)
    a.jr("jr nz,c_clearloop", 0x20, "c_clearloop")
    a.label("c_pen_ok")

    a.call("blit")
    a.label("c_done")
    a.emit("pop hl", 0xE1)
    a.emit("pop de", 0xD1)
    a.emit("pop bc", 0xC1)
    a.emit("pop af", 0xF1)
    a.emit("ret", 0xC9)

    # ---------------------------------------------------------------- blit one glyph at the pen
    a.label("blit")
    a.emit("ld a,[0xD412]", 0xFA, CODE & 0xFF, CODE >> 8)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0", 0x26, 0x00)
    a.emit("add hl,hl", 0x29)
    a.emit("add hl,hl", 0x29)
    a.emit("add hl,hl", 0x29)
    a.emit("ld bc,0x7C60", 0x01, GLYPH_BASE & 0xFF, GLYPH_BASE >> 8)
    a.emit("add hl,bc", 0x09)
    a.emit("ld d,h", 0x54)
    a.emit("ld e,l", 0x5D)

    a.emit("ld hl,0xD400", 0x21, PEN & 0xFF, PEN >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.emit("ld a,[hl]", 0x7E)
    a.emit("ld b,a", 0x47)
    a.emit("and 7", 0xE6, 0x07)
    a.emit("ld [0xD416],a", 0xEA, SHIFT & 0xFF, SHIFT >> 8)
    a.emit("ld a,b", 0x78)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("ld c,a", 0x4F)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr z,bmp_ready", 0x28, "bmp_ready")
    a.emit("ld a,c", 0x79)
    a.emit("add a,0x80", 0xC6, 0x80)
    a.emit("ld c,a", 0x4F)
    a.label("bmp_ready")
    a.emit("ld a,c", 0x79)
    a.emit("add a,BMP0 & 0xFF", 0xC6, BMP0 & 0xFF)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0xD3", 0x26, BMP0 >> 8)

    a.emit("ld a,8", 0x3E, 0x08)
    a.emit("ld [0xD417],a", 0xEA, ROW & 0xFF, ROW >> 8)
    a.label("row_body")
    a.emit("ld a,[de]", 0x1A)
    a.emit("inc de", 0x13)
    a.emit("ld b,a", 0x47)
    a.emit("ld a,[0xD416]", 0xFA, SHIFT & 0xFF, SHIFT >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr z,noshift", 0x28, "noshift")
    a.emit("ld c,a", 0x4F)
    a.emit("ld a,b", 0x78)
    a.emit("ld b,0", 0x06, 0x00)
    a.label("shiftloop")
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("rr b", 0xCB, 0x18)
    a.emit("dec c", 0x0D)
    a.jr("jr nz,shiftloop", 0x20, "shiftloop")
    a.jr("jr or_byte", 0x18, "or_byte")
    a.label("noshift")
    a.emit("ld a,b", 0x78)
    a.emit("ld b,0", 0x06, 0x00)
    a.label("or_byte")
    a.emit("or [hl]", 0xB6)
    a.emit("ld [hl],a", 0x77)
    a.emit("ld a,[0xD416]", 0xFA, SHIFT & 0xFF, SHIFT >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr z,next_row", 0x28, "next_row")
    a.emit("inc hl", 0x23)
    a.emit("ld a,b", 0x78)
    a.emit("or [hl]", 0xB6)
    a.emit("ld [hl],a", 0x77)
    a.emit("dec hl", 0x2B)
    a.label("next_row")
    a.emit("ld a,l", 0x7D)
    a.emit("add a,16", 0xC6, 0x10)
    a.emit("ld l,a", 0x6F)
    a.jr("jr nc,row_cont", 0x30, "row_cont")
    a.emit("inc h", 0x24)
    a.label("row_cont")
    a.emit("ld a,[0xD417]", 0xFA, ROW & 0xFF, ROW >> 8)
    a.emit("dec a", 0x3D)
    a.emit("ld [0xD417],a", 0xEA, ROW & 0xFF, ROW >> 8)
    a.jr("jr nz,row_body", 0x20, "row_body")

    # pen += advance[code]
    a.emit("ld a,[0xD412]", 0xFA, CODE & 0xFF, CODE >> 8)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0", 0x26, 0x00)
    a.emit("ld bc,0x7C00", 0x01, ADV_BASE & 0xFF, ADV_BASE >> 8)
    a.emit("add hl,bc", 0x09)
    a.emit("ld a,[hl]", 0x7E)
    a.emit("ld c,a", 0x4F)
    a.emit("ld hl,0xD400", 0x21, PEN & 0xFF, PEN >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.emit("ld a,c", 0x79)
    a.emit("add a,[hl]", 0x86)
    a.emit("ld [hl],a", 0x77)
    a.emit("ret", 0xC9)
    return a


def build_advance() -> Asm:
    """bank 5: decide whether this character starts a new 8-px cell.

    The builder advances its tile slot (0xC700) and column (0xC705) once per character, which is what caps a line at
    16 characters. With a variable-width font a cell holds two or three glyphs, so the advance has to be driven by the
    pen instead: the slot and column move only when the pen has crossed into a new 8-px cell. The engine's own wrap
    check (column >= 16) then still sees *cells*, and a line fills the 128 px the box has.
    """
    a = Asm(ADVANCE_BASE)
    a.emit("push af", 0xF5)
    a.emit("push bc", 0xC5)
    a.emit("push hl", 0xE5)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0", 0x26, 0x00)
    a.emit("ld bc,0xD400", 0x01, PEN & 0xFF, PEN >> 8)
    a.emit("add hl,bc", 0x09)
    a.emit("ld a,[hl]", 0x7E)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)                  # A = the cell the pen is in now
    a.emit("ld b,a", 0x47)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0", 0x26, 0x00)
    a.emit("ld c,LASTCELL & 0xFF", 0x0E, LASTCELL & 0xFF)
    a.emit("add hl,bc", 0x09)
    a.emit("ld a,[hl]", 0x7E)                    # the cell we were in
    a.emit("cp b", 0xB8)
    a.jr("jr nc,adv_done", 0x30, "adv_done")     # still the same cell: nothing to advance
    a.emit("ld [hl],b", 0x70)
    a.emit("ld hl,0xC700", 0x21, 0x00, 0xC7)
    a.emit("inc [hl]", 0x34)
    a.emit("ld hl,0xC705", 0x21, 0x05, 0xC7)
    a.emit("inc [hl]", 0x34)
    a.label("adv_done")
    a.emit("pop hl", 0xE1)
    a.emit("pop bc", 0xC1)
    a.emit("pop af", 0xF1)
    a.emit("ret", 0xC9)
    return a


def stub() -> list[tuple[int, bytes]]:
    """Bank-0 segments, each in a free run of its own."""
    entry = Asm(STUB)
    entry.emit("ld a,EXEC_BANK", 0x3E, EXEC_BANK)
    entry.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    entry.emit("jp 0x7AE2", 0xC3, EXEC_BASE & 0xFF, EXEC_BASE >> 8)

    body = Asm(COPY_STUB)
    body.emit("ld a,0x2A", 0x3E, 0x2A)
    body.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    body.emit("ld b,16", 0x06, 0x10)
    body.label("copyloop")
    body.emit("ld a,[hl+]", 0x2A)
    body.emit("ld [de],a", 0x12)
    body.emit("inc e", 0x1C)
    body.emit("dec b", 0x05)
    body.jr("jr nz,copyloop", 0x20, "copyloop")
    body.emit("ld a,EXEC_BANK", 0x3E, EXEC_BANK)
    body.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    body.emit("ret", 0xC9)
    pad = TAIL_STUB - (COPY_STUB + len(body.code))
    if pad < 0:
        raise SystemExit(f"copy stub overlaps the tail by {-pad} bytes")
    body.emit(f"nop x{pad}", *([0x00] * pad))
    body.emit("ld a,1", 0x3E, 0x01)
    body.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    body.emit("pop hl", 0xE1)
    body.emit("pop de", 0xD1)
    body.emit("pop bc", 0xC1)
    body.emit("pop af", 0xF1)
    body.emit("ret", 0xC9)

    # the compose needs no stub: it lives in bank 5, the same bank as the builder that calls it
    segs = [(STUB, entry.bytes()), (COPY_STUB, body.bytes())]
    for addr, blob in segs:
        print(f"  stub {addr:#06X}..{addr + len(blob) - 1:#06X}  ({len(blob)} bytes)")
    return segs


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    ex = build_executor()
    co = build_compose()
    ad = build_advance()
    (OUT / "executor.bin").write_bytes(ex.bytes())
    (OUT / "compose.bin").write_bytes(co.bytes())
    (OUT / "advance.bin").write_bytes(ad.bytes())
    print(f"executor: {len(ex.code)} bytes at bank {EXEC_BANK}:{EXEC_BASE:#06X}")
    print(f"compose:  {len(co.code)} bytes at {COMPOSE_BASE:#06X}..{COMPOSE_BASE + len(co.code) - 1:#06X}")
    print(f"advance:  {len(ad.code)} bytes at {ADVANCE_BASE:#06X}..{ADVANCE_BASE + len(ad.code) - 1:#06X}")
    if COMPOSE_BASE + len(co.code) > ADV_BASE:
        raise SystemExit(f"compose code ({len(co.code)} B) runs into the advance table")
    if ADVANCE_BASE + len(ad.code) > 0x8000:
        raise SystemExit(f"advance code ({len(ad.code)} B) runs past the end of bank 5")
    for addr, blob in stub():
        if addr + len(blob) > 0x4000:
            raise SystemExit(f"stub at {addr:#06X} runs past the free run")
    for off, text, bs in ex.listing:
        print(f"  {off:04X}  {text:<22} {bs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
