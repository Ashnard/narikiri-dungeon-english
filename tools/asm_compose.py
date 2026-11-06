"""asm_compose.py: assemble the 4px pair-composition routines for the Game Boy and print a listing.

Purpose
-------
The engine copies ONE 8x8 tile per character from the font into that character's tile slot. For a 4px advance two 4px
glyphs share one 16-byte tile: each tile row holds glyph A in the high nibble and glyph B in the low nibble, and because
the existing font stores both bitplanes identically (`00 00 78 78 2C 2C ...`), both plane bytes receive the same byte.

`compose_l` writes one glyph's left half (high nibble), `compose_r` ORs its right half (low nibble). The caller picks by
column parity, which keeps parity logic out of the routines.

Scratch layout: 0xD000 + (column>>1)*16 — 18 pairs per page (2 lines x 36 characters / 2). WRAM 0xD000-0xD0FF reads as
0xAA filler at the prologue, i.e. unused by the engine.

Constraints that shape the code
-------------------------------
- The routines must live in **bank 0** (fixed): they switch banks, and code in the 0x4000-0x7FFF window would unmap
  itself. They restore bank 5 before returning, because the only caller is the builder in bank 5.
- The packed font is at bank 0x2A, address 0x583A, **indexed by charset position** (space first), so the index is
  `code - 0x20`, 4 bytes per glyph, two rows per byte.

A simplification worth recording: for the left half the output byte is simply `font_byte & 0xF0` (row 2i already sits in
the high nibble), and for the second row `(font_byte & 0x0F) << 4`. No nibble swap is needed at all.

    python -X utf8 tools/asm_compose.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "font4"

FONT_ADDR = 0x583A
FONT_BANK = 0x2A
CALLER_BANK = 0x05
SCRATCH_HI = 0xD0
CHARSET_BASE = 0x20


class Asm:
    def __init__(self):
        self.code = bytearray()
        self.labels = {}
        self.fixups = []
        self.listing = []

    def label(self, name):
        self.labels[name] = len(self.code)
        self.listing.append((len(self.code), f"{name}:", ""))

    def emit(self, name, *bs):
        self.listing.append((len(self.code), name, " ".join(f"{b:02X}" for b in bs)))
        self.code.extend(bs)

    def jr_nz(self, target):
        self.listing.append((len(self.code), f"jr nz,{target}", ""))
        self.code.extend((0x20, 0))
        self.fixups.append((len(self.code) - 1, target))

    def resolve(self):
        for pos, target in self.fixups:
            rel = self.labels[target] - (pos + 1)
            if not -128 <= rel <= 127:
                raise ValueError(f"jr out of range to {target}")
            self.code[pos] = rel & 0xFF


def prologue(a):
    """Common setup: A = character code, B = column. Leaves HL = font pointer, DE = scratch, B = 4."""
    a.label("compose")
    a.emit("push af", 0xF5)
    a.emit("push bc", 0xC5)
    a.emit("push de", 0xD5)
    a.emit("push hl", 0xE5)
    a.emit("ld e,b", 0x58)                 # E = column
    # font pointer = 0x583A + (code - 0x20) * 4
    a.emit("sub 0x20", 0xD6, CHARSET_BASE)
    a.emit("ld l,a", 0x6F)
    a.emit("ld h,0", 0x26, 0x00)
    a.emit("add hl,hl", 0x29)
    a.emit("add hl,hl", 0x29)
    a.emit("ld bc,0x583A", 0x01, FONT_ADDR & 0xFF, FONT_ADDR >> 8)
    a.emit("add hl,bc", 0x09)
    # scratch pointer = 0xD000 + (column >> 1) * 16
    a.emit("ld a,e", 0x7B)
    a.emit("srl a", 0xCB, 0x3F)            # A = pair index
    a.emit("ld b,a", 0x47)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)
    a.emit("srl a", 0xCB, 0x3F)            # pair >> 4
    a.emit("add a,0xD0", 0xC6, SCRATCH_HI)
    a.emit("ld d,a", 0x57)
    a.emit("ld a,b", 0x78)
    a.emit("and 0x0F", 0xE6, 0x0F)
    a.emit("add a,a", 0x87)
    a.emit("add a,a", 0x87)
    a.emit("add a,a", 0x87)
    a.emit("add a,a", 0x87)                # (pair & 0x0F) * 16
    a.emit("ld e,a", 0x5F)                 # DE = scratch
    a.emit("ld a,0x2A", 0x3E, FONT_BANK)
    a.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    a.emit("ld b,4", 0x06, 0x04)


def epilogue(a):
    a.emit("ld a,0x05", 0x3E, CALLER_BANK)
    a.emit("ld [0x2100],a", 0xEA, 0x00, 0x21)
    a.emit("pop hl", 0xE1)
    a.emit("pop de", 0xD1)
    a.emit("pop bc", 0xC1)
    a.emit("pop af", 0xF1)
    a.emit("ret", 0xC9)
    a.resolve()


def build_left():
    a = Asm()
    prologue(a)
    a.label("loop")
    a.emit("ld a,[hl+]", 0x2A)
    a.emit("ld c,a", 0x4F)
    a.emit("and 0xF0", 0xE6, 0xF0)         # row 2i, already in the high nibble
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("ld [de],a", 0x12)              # second bitplane
    a.emit("inc de", 0x13)
    a.emit("ld a,c", 0x79)
    a.emit("and 0x0F", 0xE6, 0x0F)         # row 2i+1
    a.emit("add a,a", 0x87)
    a.emit("add a,a", 0x87)
    a.emit("add a,a", 0x87)
    a.emit("add a,a", 0x87)                # into the high nibble
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("dec b", 0x05)
    a.jr_nz("loop")
    epilogue(a)
    return a


def build_right():
    """OR the right half in. The font byte is read twice so the pointer only advances once, avoiding a squeeze on the
    registers (B is the loop counter, DE the scratch pointer, and OR only works against (HL))."""
    a = Asm()
    prologue(a)
    a.label("loop")
    a.emit("ld a,[hl]", 0x7E)              # row 2i, pointer not advanced yet
    a.emit("and 0xF0", 0xE6, 0xF0)
    a.emit("swap a", 0xCB, 0x37)           # value into the low nibble
    a.emit("ld c,a", 0x4F)
    a.emit("ld a,[de]", 0x1A)
    a.emit("or c", 0xB1)
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("ld a,[de]", 0x1A)
    a.emit("or c", 0xB1)
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("ld a,[hl+]", 0x2A)             # read again, now advance
    a.emit("and 0x0F", 0xE6, 0x0F)         # row 2i+1
    a.emit("ld c,a", 0x4F)
    a.emit("ld a,[de]", 0x1A)
    a.emit("or c", 0xB1)
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("ld a,[de]", 0x1A)
    a.emit("or c", 0xB1)
    a.emit("ld [de],a", 0x12)
    a.emit("inc de", 0x13)
    a.emit("dec b", 0x05)
    a.jr_nz("loop")
    epilogue(a)
    return a


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, builder in (("compose_l", build_left), ("compose_r", build_right)):
        a = builder()
        (OUT / f"{name}.bin").write_bytes(bytes(a.code))
        total += len(a.code)
        print(f"{name}: {len(a.code)} bytes")
        for off, label, bs in a.listing:
            print(f"  {off:04X}  {label:<18} {bs}")
        print()
    print(f"total {total} bytes; bank 0 has 225 free at 0x3F1F -> {'fits' if total <= 225 else 'TOO BIG'}")


if __name__ == "__main__":
    main()
