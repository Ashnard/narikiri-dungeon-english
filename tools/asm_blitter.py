"""asm_blitter.py: assemble the VWF blitter - a drop-in replacement for the display-list executor.

The executor at bank 0 `0x15F8` is: select ROM bank 0x2A, read a 4-byte record header (dest lo, dest hi, src lo,
src hi), copy 16 bytes from the source to the destination, select bank 1, return with HL holding the list pointer
past the header. The replacement does exactly that, except that when the source is a glyph of the ASCII font it
first blits the glyph into a per-line bitmap at the variable-width pen, expands the tile being copied, and copies
that instead.

Hook: 0x15F8 = `JP 0x3F1F`; the 8-byte bank-0 stub selects bank 0x80 and jumps to this code. Bank 1 is restored on
every exit path, so the caller (bank1:0x4D0A) cannot tell the difference.

Exit contract (must match the original): HL = list pointer past the header, bank 1 selected, all other registers
as the caller left them.

WRAM (pages verified untouched across prologue / room / battle by work/vwf/budget.py):

    0xD300..0xD37F   line 0 bitmap: 16 bytes per row x 8 rows, bit 7 = leftmost pixel
    0xD380..0xD3FF   line 1 bitmap
    0xD400 / 0xD401  pen in pixels for line 0 / line 1
    0xD402..0xD411   composed tile (16 bytes, 2bpp, both planes equal - the game's own font convention)
    0xD412           glyph code
    0xD414           line (0 / 1)
    0xD415           column within the line (0..15)
    0xD416           pen & 7
    0xD417           row counter
    0xD41C/0xD41D    destination (VRAM tile address)

ROM bank 0x80: code at 0x4000, advances (256 B) at 0x4200, glyphs (256 x 8 B) at 0x4300.

    python -X utf8 tools/asm_blitter.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "vwf"

CODE_BASE = 0x4000
ADV_BASE = 0x4200
GLYPH_BASE = 0x4300
STUB = 0x3F1F           # bank 0: entry (8 bytes)
COPY_STUB = 0x3F7F      # bank 0: 16-byte copy that restores bank 0x80 on return (129-byte free run)
TAIL_STUB = 0x3F92      # bank 0: select bank 1, pop the caller's registers, return
TILEIDX = 0xD41A        # the tile being expanded

BMP0 = 0xD300
PEN = 0xD400
NEXT = 0xD418           # next tile to copy, per line (0xD418 / 0xD419)
TILE = 0xD402
CODE = 0xD412
LINE = 0xD414
COL = 0xD415
SHIFT = 0xD416
ROW = 0xD417
DEST = 0xD41C

SRC_LO, SRC_N = 0x5B, 4          # source high byte 0x5B..0x5E covers codes 0x20..0x7E


class Asm:
    def __init__(self, base: int):
        self.base = base
        self.code = bytearray()
        self.labels: dict[str, int] = {}
        self.fixups: list[tuple[int, str, str, int]] = []
        self.listing: list[tuple[int, str, str]] = []

    def label(self, name: str) -> None:
        self.labels[name] = self.base + len(self.code)
        self.listing.append((self.base + len(self.code), f"{name}:", ""))

    def emit(self, text: str, *bs: int) -> None:
        self.listing.append((self.base + len(self.code), text, " ".join(f"{b:02X}" for b in bs)))
        self.code.extend(bs)

    def jr(self, text: str, op: int, target: str) -> None:
        """Two bytes: opcode + a signed offset resolved against the byte after the pair."""
        self.listing.append((self.base + len(self.code), text, ""))
        self.code.extend((op, 0x00))
        after = self.base + len(self.code)                    # address of the byte following the jr
        self.fixups.append((len(self.code) - 1, target, "rel", after, op))

    def jp(self, text: str, op: int, target: str) -> None:
        """Three bytes: opcode + a 16-bit absolute target."""
        self.listing.append((self.base + len(self.code), text, ""))
        self.code.extend((op, 0x00, 0x00))
        self.fixups.append((len(self.code) - 2, target, "abs", 0, op))

    def jp_abs(self, text: str, op: int, addr: int) -> None:
        """Jump to a fixed address outside this blob (a stub in the fixed bank)."""
        self.emit(text, op, addr & 0xFF, addr >> 8)

    def call_abs(self, text: str, addr: int) -> None:
        self.jp_abs(text, 0xCD, addr)

    def call(self, target: str) -> None:
        self.jp(f"call {target}", 0xCD, target)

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


def build(no_copy: bool = False, null: bool = False) -> Asm:
    """no_copy: compose only, no VRAM traffic. null: return at once - both are timing diagnostics."""
    a = Asm(CODE_BASE)
    a.emit("push af", 0xF5)
    a.emit("push bc", 0xC5)
    a.emit("push de", 0xD5)

    # ---- record header: dest (kept in WRAM), src (BC)
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld [0xD41C],a", 0xEA, DEST & 0xFF, DEST >> 8)
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld [0xD41D],a", 0xEA, (DEST + 1) & 0xFF, DEST >> 8)
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld c,a", 0x4F)
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld b,a", 0x47)
    a.emit("push hl", 0xE5)                 # list pointer; restored on the way out

    # ---- a font glyph?
    a.emit("ld a,b", 0x78)
    a.emit("sub 0x5B", 0xD6, SRC_LO)
    a.emit("cp 4", 0xFE, SRC_N)
    a.jp("jp nc,plain", 0xD2, "plain")

    if null:
        # diagnostic: return without composing or copying - isolates "is it our work that breaks the engine?"
        a.jp_abs("jp tail", 0xC3, TAIL_STUB)

    # code = ((b - 0x59) << 4) | (c >> 4)
    a.emit("ld a,b", 0x78)
    a.emit("sub 0x59", 0xD6, 0x59)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("ld h,a", 0x67)
    a.emit("ld a,c", 0x79)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("and 0x0F", 0xE6, 0x0F)
    a.emit("or h", 0xB4)
    a.emit("ld [0xD412],a", 0xEA, CODE & 0xFF, CODE >> 8)

    # line/column from the destination tile: slot = (dest - 0x8000) >> 4
    a.emit("ld a,[0xD41D]", 0xFA, (DEST + 1) & 0xFF, DEST >> 8)
    a.emit("sub 0x80", 0xD6, 0x80)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("ld h,a", 0x67)
    a.emit("ld a,[0xD41C]", 0xFA, DEST & 0xFF, DEST >> 8)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("and 0x0F", 0xE6, 0x0F)
    a.emit("or h", 0xB4)                    # A = slot (0xE0..0xFF)
    a.emit("ld h,a", 0x67)
    a.emit("and 0x0F", 0xE6, 0x0F)
    a.emit("ld [0xD415],a", 0xEA, COL & 0xFF, COL >> 8)
    a.emit("ld a,h", 0x7C)
    a.emit("and 0x10", 0xE6, 0x10)
    a.emit("swap a", 0xCB, 0x37)
    a.emit("ld [0xD414],a", 0xEA, LINE & 0xFF, LINE >> 8)

    # ---- first column of a line resets that line's pen
    a.emit("ld a,[0xD415]", 0xFA, COL & 0xFF, COL >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr nz,pen_ok", 0x20, "pen_ok")
    a.emit("ld hl,0xD400", 0x21, PEN & 0xFF, PEN >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.emit("ld [hl],0", 0x36, 0x00)
    # a fresh line also clears its bitmap - otherwise the previous page's ink is ORed into
    a.emit("ld hl,0xD300", 0x21, BMP0 & 0xFF, BMP0 >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr z,clear", 0x28, "clear")
    a.emit("ld hl,0xD380", 0x21, (BMP0 + 0x80) & 0xFF, (BMP0 + 0x80) >> 8)
    a.label("clear")
    a.emit("xor a", 0xAF)
    a.emit("ld b,128", 0x06, 0x80)
    a.label("clearloop")
    a.emit("ld [hl+],a", 0x22)
    a.emit("dec b", 0x05)
    a.jr("jr nz,clearloop", 0x20, "clearloop")
    a.label("pen_ok")

    a.call("blit")

    if no_copy:
        a.jp_abs("jp tail", 0xC3, TAIL_STUB)

    # ---------------------------------------------------------------- copy every tile the pen has finished
    # A tile is final once the pen has passed its right edge, so copy lazily: at most one per call, and the
    # partial tile plus the blanked tail cells are finished on the line's last character.
    a.label("copyloop")
    a.emit("ld hl,0xD400", 0x21, PEN & 0xFF, PEN >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)                      # HL -> PEN[line]
    a.emit("ld a,[hl]", 0x7E)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)                 # A = pen >> 3 = number of complete tiles
    a.emit("ld c,a", 0x4F)
    a.emit("ld hl,0xD418", 0x21, NEXT & 0xFF, NEXT >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)                      # HL -> NEXT[line]
    a.emit("ld a,[hl]", 0x7E)
    a.emit("cp c", 0xB9)
    a.jp("jp nc,line_end", 0xD2, "line_end")    # nothing new is complete
    a.emit("ld [0xD41A],a", 0xEA, TILEIDX & 0xFF, TILEIDX >> 8)
    a.emit("inc [hl]", 0x34)                    # NEXT[line]++
    a.call("expand")
    a.call("tile_addr")                         # DE = 0x8000 + (base + tile)*16
    a.emit("ld hl,0xD402", 0x21, TILE & 0xFF, TILE >> 8)
    a.call("copy16")
    a.jp("jp copyloop", 0xC3, "copyloop")

    # ---------------------------------------------------------------- last character of the line
    a.label("line_end")

    # Blank one right-hand tile per call while the pen is still short, so the previous page's ink cannot
    # show past the end of this line's text. The engine writes the map cells itself, so only the tile
    # content needs clearing - blanking cells here would erase characters the engine has already written.
    a.emit("ld a,[0xD415]", 0xFA, COL & 0xFF, COL >> 8)
    a.emit("cp 8", 0xFE, 0x08)
    a.jp("jp nc,after_blank", 0xD2, "after_blank")
    a.emit("add a,8", 0xC6, 0x08)               # tile 8..15: always beyond a 16-character line's ink
    a.emit("ld [0xD41A],a", 0xEA, TILEIDX & 0xFF, TILEIDX >> 8)
    a.call("tile_addr")                         # DE = its VRAM address
    a.emit("xor a", 0xAF)
    a.emit("ld b,16", 0x06, 0x10)
    a.label("zeroloop")
    a.emit("ld [de],a", 0x12)
    a.emit("inc e", 0x1C)
    a.emit("dec b", 0x05)
    a.jr("jr nz,zeroloop", 0x20, "zeroloop")
    a.label("after_blank")

    a.emit("ld a,[0xD415]", 0xFA, COL & 0xFF, COL >> 8)
    a.emit("cp 15", 0xFE, 0x0F)
    a.jp("jp nz,handover", 0xC2, "handover")

    # the tile the pen is inside is final now that the line is over
    a.emit("ld hl,0xD400", 0x21, PEN & 0xFF, PEN >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.emit("ld a,[hl]", 0x7E)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("ld [0xD41A],a", 0xEA, TILEIDX & 0xFF, TILEIDX >> 8)
    a.call("expand")
    a.call("tile_addr")
    a.emit("ld hl,0xD402", 0x21, TILE & 0xFF, TILE >> 8)
    a.call("copy16")

    a.label("handover")
    a.jp_abs("jp tail", 0xC3, TAIL_STUB)

    # ---------------------------------------------------------------- DE = VRAM address of tile (base + T)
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

    a.label("copy16")
    a.call_abs("call copy16", COPY_STUB)   # bank 0: copy 16 bytes HL->DE
    a.emit("ret", 0xC9)

    # ---- not a glyph: copy straight from the original source, through the same bank-0 stub
    a.label("plain")
    a.emit("ld h,b", 0x60)
    a.emit("ld l,c", 0x69)
    a.emit("ld a,[0xD41C]", 0xFA, DEST & 0xFF, DEST >> 8)
    a.emit("ld e,a", 0x5F)
    a.emit("ld a,[0xD41D]", 0xFA, (DEST + 1) & 0xFF, DEST >> 8)
    a.emit("ld d,a", 0x57)
    a.call_abs("call copy16", COPY_STUB)
    a.jp_abs("jp tail", 0xC3, TAIL_STUB)

    # ---------------------------------------------------------------- blit one glyph
    a.label("blit")
    # DE = glyph pointer = GLYPH_BASE + code*8
    a.emit("ld a,[0xD412]", 0xFA, CODE & 0xFF, CODE >> 8)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0", 0x26, 0x00)
    a.emit("add hl,hl", 0x29)
    a.emit("add hl,hl", 0x29)
    a.emit("add hl,hl", 0x29)
    a.emit("ld bc,0x4300", 0x01, GLYPH_BASE & 0xFF, GLYPH_BASE >> 8)
    a.emit("add hl,bc", 0x09)
    a.emit("ld d,h", 0x54)
    a.emit("ld e,l", 0x5D)

    # B = pen of this line; SHIFT = pen & 7; HL = bitmap byte at the pen's column
    a.emit("ld hl,0xD400", 0x21, PEN & 0xFF, PEN >> 8)
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("add a,l", 0x85)
    a.emit("ld l,a", 0x6F)
    a.emit("ld a,[hl]", 0x7E)               # pen
    a.emit("ld b,a", 0x47)
    a.emit("and 7", 0xE6, 0x07)
    a.emit("ld [0xD416],a", 0xEA, SHIFT & 0xFF, SHIFT >> 8)
    a.emit("ld a,b", 0x78)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)             # pen >> 3
    a.emit("ld c,a", 0x4F)                  # C = byte within the row
    a.emit("ld a,[0xD414]", 0xFA, LINE & 0xFF, LINE >> 8)
    a.emit("or a", 0xB7)
    a.jr("jr z,bmp_ready", 0x28, "bmp_ready")
    a.emit("ld a,c", 0x79)
    a.emit("add a,0x80", 0xC6, 0x80)        # line 1 lives at +0x80
    a.emit("ld c,a", 0x4F)
    a.label("bmp_ready")
    a.emit("ld a,c", 0x79)
    a.emit("add a,BMP0 & 0xFF", 0xC6, BMP0 & 0xFF)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0xD3", 0x26, BMP0 >> 8)

    a.emit("ld a,8", 0x3E, 0x08)
    a.emit("ld [0xD417],a", 0xEA, ROW & 0xFF, ROW >> 8)
    a.label("row_body")
    a.emit("ld a,[de]", 0x1A)               # glyph byte for this row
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
    a.emit("rr b", 0xCB, 0x18)              # carry -> spill byte, from the top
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
    a.emit("ld bc,0x4200", 0x01, ADV_BASE & 0xFF, ADV_BASE >> 8)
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

    # ---------------------------------------------------------------- expand the tile being copied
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


def stub() -> list[tuple[int, bytes]]:
    """Bank-0 segments, each placed in a free run of its own (the runs are not adjacent).

    Segment 1 at STUB: select bank 0x80 and jump into the blitter.
    Segment 2 at COPY_STUB: the 16-byte copy (select bank 0x2A, copy HL->DE, restore bank 0x80 so the blitter keeps
    its own mapping) immediately followed by the tail (select bank 1, pop the caller's registers, return).
    """
    entry = Asm(STUB)
    entry.emit("ld a,0x80", 0x3E, 0x80)
    entry.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    entry.emit("jp 0x4000", 0xC3, CODE_BASE & 0xFF, CODE_BASE >> 8)
    if len(entry.code) != 8:
        raise SystemExit(f"entry stub is {len(entry.code)} bytes, expected 8")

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
    body.emit("ld a,0x80", 0x3E, 0x80)          # back to the font bank so the blitter resumes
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
    end = COPY_STUB + len(body.code)
    if end > 0x4000:
        raise SystemExit(f"stub runs to {end:#06X}, past the free run at 0x3F7F..0x3FFF")
    return [(STUB, entry.bytes()), (COPY_STUB, body.bytes())]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    a = build()
    code = a.bytes()
    (OUT / "blitter.bin").write_bytes(code)
    print(f"blitter: {len(code)} bytes, {CODE_BASE:#06X}..{CODE_BASE + len(code) - 1:#06X} in bank 0x80")
    print(f"spare before the advance table: {ADV_BASE - CODE_BASE - len(code)} bytes")
    for addr, blob in stub():
        print(f"stub segment: {len(blob)} bytes at {addr:#06X}..{addr + len(blob) - 1:#06X}")
    print("exit paths: bank 1 restored, HL = list pointer, stack balanced")
    for off, text, bs in a.listing:
        print(f"  {off:04X}  {text:<22} {bs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
