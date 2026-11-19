"""disasm.py: a small SM83 (Game Boy CPU) disassembler, so the text engine can be read instead of guessed at.

Three rounds of hunting the line-wrap constant by pattern and by bulk experiment failed, which is the signal that
guessing has to stop. This prints real instructions for a ROM range so a routine can be followed by eye.

Decoding uses the CPU's documented x/y/z opcode split rather than a hand-written table, which is what keeps the tables
above small and correct. CB-prefixed instructions are handled too. Undefined opcodes print as `db`.

    python -X utf8 tools/research/disasm.py --at 0x119753 --count 60
    python -X utf8 tools/research/disasm.py --at 0x119300 --to 0x119A00
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

ROM = nd.ROOT / "build" / "topnd_en.gbc"

R8 = ["B", "C", "D", "E", "H", "L", "(HL)", "A"]
RP = ["BC", "DE", "HL", "SP"]          # z==1 straight 16-bit
RP2 = ["BC", "DE", "HL", "AF"]         # push/pop
COND = ["NZ", "Z", "NC", "C"]
ALU = ["ADD A,", "ADC A,", "SUB ", "SBC A,", "AND ", "XOR ", "OR ", "CP "]
ROT = ["RLC", "RRC", "RL", "RR", "SLA", "SRA", "SWAP", "SRL"]


def signed(byte):
    return byte - 256 if byte > 127 else byte


def instr(data, pc):
    """Return (length, text) for the instruction at file offset `pc`."""
    op = data[pc]
    n = data[pc + 1] if pc + 1 < len(data) else 0
    nn = (data[pc + 1] | (data[pc + 2] << 8)) if pc + 2 < len(data) else 0
    x, y, z = op >> 6, (op >> 3) & 7, op & 7
    p, q = y >> 1, y & 1

    if op == 0xCB:
        sub = data[pc + 1]
        reg = R8[sub & 7]
        sx, sy = sub >> 6, (sub >> 3) & 7
        if sx == 0:
            return 2, f"{ROT[sy]} {reg}"
        if sx == 1:
            return 2, f"BIT {sy},{reg}"
        if sx == 2:
            return 2, f"RES {sy},{reg}"
        return 2, f"SET {sy},{reg}"

    if x == 1:
        return (1, "HALT") if op == 0x76 else (1, f"LD {R8[y]},{R8[z]}")
    if x == 2:
        return 1, f"{ALU[y]}{R8[z]}"

    if x == 0:
        if z == 0:
            if y == 0:
                return 1, "NOP"
            if y == 1:
                return 3, f"LD ({nn:#06x}),SP"
            if y == 2:
                return 2, f"STOP {n:#04x}"
            if y == 3:
                return 2, f"JR {signed(n):+#05x}"
            return 2, f"JR {COND[y - 4]},{signed(n):+#05x}"
        if z == 1:
            return (3, f"LD {RP[p]},{nn:#06x}") if q == 0 else (1, f"ADD HL,{RP[p]}")
        if z == 2:
            if p == 0:
                return 1, "LD (BC),A" if q == 0 else "LD A,(BC)"
            if p == 1:
                return 1, "LD (DE),A" if q == 0 else "LD A,(DE)"
            if p == 2:
                return 1, "LD (HL+),A" if q == 0 else "LD A,(HL+)"
            return 1, "LD (HL-),A" if q == 0 else "LD A,(HL-)"
        if z == 3:
            return 1, f"{'INC' if q == 0 else 'DEC'} {RP[p]}"
        if z == 4:
            return 1, f"INC {R8[y]}"
        if z == 5:
            return 1, f"DEC {R8[y]}"
        if z == 6:
            return 2, f"LD {R8[y]},{n:#04x}"
        return 1, ["RLCA", "RRCA", "RLA", "RRA", "DAA", "CPL", "SCF", "CCF"][y]

    # x == 3
    if z == 0:
        if y == 0:
            return 1, "RET NZ"
        if y == 1:
            return 1, "RET Z"
        if y == 2:
            return 1, "RET NC"
        if y == 3:
            return 1, "RET C"
        if y == 4:
            return 2, f"LDH ({n:#04x}),A"
        if y == 5:
            return 2, f"ADD SP,{signed(n):+#05x}"
        if y == 6:
            return 2, f"LDH A,({n:#04x})"
        return 2, f"LD HL,SP{signed(n):+#05x}"
    if z == 1:
        if q == 0:
            return 1, f"POP {RP2[p]}"
        return 1, ["RET", "RETI", "JP (HL)", "LD SP,HL"][p]
    if z == 2:
        if y < 4:
            return 3, f"JP {COND[y]},{nn:#06x}"
        if y == 4:
            return 1, "LD (C),A"
        if y == 5:
            return 3, f"LD ({nn:#06x}),A"
        if y == 6:
            return 1, "LD A,(C)"
        return 3, f"LD A,({nn:#06x})"
    if z == 3:
        return {0: (3, f"JP {nn:#06x}"), 1: (1, "(CB prefix)"), 6: (1, "DI"), 7: (1, "EI")}.get(
            y, (1, f"db {op:#04x}"))
    if z == 4:
        return (3, f"CALL {COND[y]},{nn:#06x}") if y < 4 else (1, f"db {op:#04x}")
    if z == 5:
        return (1, f"PUSH {RP2[p]}") if q == 0 else (3, f"CALL {nn:#06x}")
    if z == 6:
        return 2, f"{ALU[y]}{n:#04x}"
    return 1, f"RST {y * 8:#04x}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--at", required=True)
    ap.add_argument("--rom", type=Path, default=ROM,
                    help="ROM image to disassemble (defaults to the classic English build)")
    ap.add_argument("--count", type=int, default=40)
    ap.add_argument("--to", default=None)
    args = ap.parse_args()

    data = args.rom.read_bytes()
    pc = int(args.at, 0)
    stop = int(args.to, 0) if args.to else None
    emitted = 0
    while pc < len(data) and (emitted < args.count if stop is None else pc < stop):
        length, text = instr(data, pc)
        bank = pc // 0x4000
        addr = pc if bank == 0 else 0x4000 + (pc % 0x4000)
        print(f"{pc:06X} [b{bank:2d}] {addr:04X}  {data[pc:pc + length].hex(' '):<9}  {text}")
        pc += max(1, length)
        emitted += 1


if __name__ == "__main__":
    main()
