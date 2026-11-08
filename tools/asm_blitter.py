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
COPY_STUB = 0x3F27      # bank 0: copy + bank restore + pops (23 bytes); the run is 33 bytes to 0x3F3F

BMP0 = 0xD300
PEN = 0xD400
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


def build() -> Asm:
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
    a.call("expand")
    a.emit("ld hl,0xD402", 0x21, TILE & 0xFF, TILE >> 8)
    a.jr("jr copy", 0x18, "copy")

    # ---- not a glyph: copy straight from the original source
    a.label("plain")
    a.emit("ld h,b", 0x60)
    a.emit("ld l,c", 0x69)

    # ---- hand over to the bank-0 copy stub: it selects bank 0x2A, copies, restores bank 1 and pops.
    #      This cannot happen here - switching the ROM bank would unmap this very code.
    a.label("copy")
    a.emit("ld a,[0xD41C]", 0xFA, DEST & 0xFF, DEST >> 8)
    a.emit("ld e,a", 0x5F)
    a.emit("ld a,[0xD41D]", 0xFA, (DEST + 1) & 0xFF, DEST >> 8)
    a.emit("ld d,a", 0x57)
    a.emit("jp 0x3F27", 0xC3, COPY_STUB & 0xFF, COPY_STUB >> 8)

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
    a.emit("ld a,[0xD415]", 0xFA, COL & 0xFF, COL >> 8)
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


def stub() -> bytes:
    """Bank 0 (always mapped): the entry that selects the font bank, and the copy stub it returns to.

    Entry: select bank 0x80 and jump to the blitter. Copy stub: the blitter jumps here with HL = source, DE =
    destination; it selects bank 0x2A, copies 16 bytes, restores bank 1 and pops the caller's registers - the same
    tail the original executor has, and it has to live in the fixed bank for exactly that reason.
    """
    a = Asm(STUB)
    a.emit("ld a,0x80", 0x3E, 0x80)
    a.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    a.emit("jp 0x4000", 0xC3, CODE_BASE & 0xFF, CODE_BASE >> 8)
    assert a.base + len(a.code) == COPY_STUB, f"entry stub is {len(a.code)} bytes, copy stub must start at {COPY_STUB:#06X}"
    a.emit("ld a,0x2A", 0x3E, 0x2A)
    a.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    a.emit("ld b,16", 0x06, 0x10)
    a.label("copyloop")
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld [de],a", 0x12)
    a.emit("inc e", 0x1C)
    a.emit("dec b", 0x05)
    a.jr("jr nz,copyloop", 0x20, "copyloop")
    a.emit("ld a,1", 0x3E, 0x01)
    a.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    a.emit("pop hl", 0xE1)
    a.emit("pop de", 0xD1)
    a.emit("pop bc", 0xC1)
    a.emit("pop af", 0xF1)
    a.emit("ret", 0xC9)
    return a.bytes()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    a = build()
    code = a.bytes()
    (OUT / "blitter.bin").write_bytes(code)
    print(f"blitter: {len(code)} bytes, {CODE_BASE:#06X}..{CODE_BASE + len(code) - 1:#06X} in bank 0x80")
    print(f"stub: {len(stub())} bytes at {STUB:#06X}; "
          f"spare before the advance table: {ADV_BASE - CODE_BASE - len(code)} bytes")
    print(f"exit paths: bank 1 restored, HL = list pointer, stack balanced")
    for off, text, bs in a.listing:
        print(f"  {off:04X}  {text:<22} {bs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
