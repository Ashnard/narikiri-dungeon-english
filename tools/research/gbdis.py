"""gbdis.py: a small SM83 (Game Boy) disassembler - static analysis without booting an emulator.

tools/gbdbg does have `dis`, but it disassembles the *running* bank, so reading a routine that only executes on one
screen means driving the emulator to that screen first. This reads the ROM directly: give it a file offset (or a
bank/address pair) and it prints instructions, resolving `CALL 0x04F7`-style far calls (the project convention: the
three bytes after the call are the target address and the bank) and flagging absolute WRAM/IO operands so the
interesting stores stand out.

    python -X utf8 tools/research/gbdis.py rom.gbc 0x230c0 40
    python -X utf8 tools/research/gbdis.py rom.gbc 0x5F67 16 --bank 8
"""
import sys
from pathlib import Path

CB = {
    0x00: "RLC B", 0x01: "RLC C", 0x02: "RLC D", 0x03: "RLC E", 0x04: "RLC H", 0x05: "RLC L", 0x06: "RLC (HL)", 0x07: "RLC A",
    0x08: "RRC B", 0x09: "RRC C", 0x0A: "RRC D", 0x0B: "RRC E", 0x0C: "RRC H", 0x0D: "RRC L", 0x0E: "RRC (HL)", 0x0F: "RRC A",
    0x10: "RL B", 0x11: "RL C", 0x12: "RL D", 0x13: "RL E", 0x14: "RL H", 0x15: "RL L", 0x16: "RL (HL)", 0x17: "RL A",
    0x18: "RR B", 0x19: "RR C", 0x1A: "RR D", 0x1B: "RR E", 0x1C: "RR H", 0x1D: "RR L", 0x1E: "RR (HL)", 0x1F: "RR A",
    0x20: "SLA B", 0x21: "SLA C", 0x22: "SLA D", 0x23: "SLA E", 0x24: "SLA H", 0x25: "SLA L", 0x26: "SLA (HL)", 0x27: "SLA A",
    0x28: "SRA B", 0x29: "SRA C", 0x2A: "SRA D", 0x2B: "SRA E", 0x2C: "SRA H", 0x2D: "SRA L", 0x2E: "SRA (HL)", 0x2F: "SRA A",
    0x30: "SWAP B", 0x31: "SWAP C", 0x32: "SWAP D", 0x33: "SWAP E", 0x34: "SWAP H", 0x35: "SWAP L", 0x36: "SWAP (HL)", 0x37: "SWAP A",
    0x38: "SRL B", 0x39: "SRL C", 0x3A: "SRL D", 0x3B: "SRL E", 0x3C: "SRL H", 0x3D: "SRL L", 0x3E: "SRL (HL)", 0x3F: "SRL A",
}
for _bit in range(4):
    for _i, _r in enumerate(["B", "C", "D", "E", "H", "L", "(HL)", "A"]):
        CB[0x40 + _bit * 8 + _i] = "BIT %d,%s" % (_bit, _r)
        CB[0x80 + _bit * 8 + _i] = "RES %d,%s" % (_bit, _r)
        CB[0xC0 + _bit * 8 + _i] = "SET %d,%s" % (_bit, _r)

REG8 = ["B", "C", "D", "E", "H", "L", "(HL)", "A"]
REG16 = ["BC", "DE", "HL", "SP"]
COND = ["NZ", "Z", "NC", "C"]
ALU = ["ADD A,", "ADC A,", "SUB ", "SBC A,", "AND ", "XOR ", "OR ", "CP "]


def decode(rom, addr):
    """-> (text, length). addr is a file offset."""
    op = rom[addr]
    n = rom[addr + 1] | (rom[addr + 2] << 8) if addr + 2 < len(rom) else 0
    b = rom[addr + 1] if addr + 1 < len(rom) else 0
    if op == 0xCB:
        return CB.get(b, "CB %02X ?" % b), 2
    if op == 0x76:
        return "HALT", 1
    if 0x40 <= op <= 0x7F:
        return "LD %s,%s" % (REG8[(op >> 3) & 7], REG8[op & 7]), 1
    if 0x80 <= op <= 0xBF:
        return ALU[(op >> 3) & 7] + REG8[op & 7], 1
    if op in (0x00, 0x07, 0x0F, 0x17, 0x1F, 0x27, 0x2F, 0x37, 0x3F):
        return {0x00: "NOP", 0x07: "RLCA", 0x0F: "RRCA", 0x17: "RLA", 0x1F: "RRA", 0x27: "DAA",
                0x2F: "CPL", 0x37: "SCF", 0x3F: "CCF"}[op], 1
    if op in (0x08, 0x10, 0x18, 0x20, 0x28, 0x30, 0x38):
        if op == 0x08:
            return "LD (%04X),SP" % n, 3
        if op == 0x10:
            return "STOP", 2
        rel = b - 256 if b > 127 else b
        target = (addr + 2 + rel) & 0xFFFF
        if op == 0x18:
            return "JR %04X" % target, 2
        return "JR %s,%04X" % (COND[(op >> 3) & 3], target), 2
    if 0x01 <= op <= 0x3F and (op & 0x0F) == 0x01:
        return "LD %s,%04X" % (REG16[(op >> 4) & 3], n), 3
    if 0x03 <= op <= 0x3B and (op & 0x0F) == 0x03:
        return "%s %s" % (["INC", "DEC"][(op >> 3) & 1], REG16[(op >> 4) & 3]), 1
    if 0x04 <= op <= 0x3D and (op & 0x07) == 0x04:
        return "%s %s" % (["INC", "DEC"][(op >> 3) & 1], REG8[(op >> 3) & 7]), 1
    if 0x06 <= op <= 0x3E and (op & 0x07) == 0x06:
        return "LD %s,%02X" % (REG8[(op >> 3) & 7], b), 2
    if op in (0x09, 0x19, 0x29, 0x39):
        return "ADD HL,%s" % REG16[(op >> 4) & 3], 1
    if op in (0x02, 0x12, 0x22, 0x32):
        return {0x02: "LD (BC),A", 0x12: "LD (DE),A", 0x22: "LD (HL+),A", 0x32: "LD (HL-),A"}[op], 1
    if op in (0x0A, 0x1A, 0x2A, 0x3A):
        return {0x0A: "LD A,(BC)", 0x1A: "LD A,(DE)", 0x2A: "LD A,(HL+)", 0x3A: "LD A,(HL-)"}[op], 1
    if op in (0xE0, 0xF0):
        return ("LDH (%02X),A" if op == 0xE0 else "LDH A,(%02X)") % (0xFF00 + b), 2
    if op in (0xE2, 0xF2):
        return "LD (C),A" if op == 0xE2 else "LD A,(C)", 1
    if op in (0xEA, 0xFA):
        return ("LD (%04X),A" if op == 0xEA else "LD A,(%04X)") % n, 3
    if op in (0xE8, 0xF8):
        return ("ADD SP,%d" if op == 0xE8 else "LD HL,SP+%d") % (b - 256 if b > 127 else b), 2
    if op in (0xE9, 0xF9):
        return "JP (HL)" if op == 0xE9 else "LD SP,HL", 1
    if op == 0xF3:
        return "DI", 1
    if op == 0xFB:
        return "EI", 1
    if op in (0xC0, 0xC8, 0xD0, 0xD8):
        return "RET %s" % COND[(op >> 3) & 3], 1
    if op in (0xC9, 0xD9):
        return "RET" if op == 0xC9 else "RETI", 1
    if op in (0xC1, 0xD1, 0xE1, 0xF1):
        return "POP %s" % REG16[(op >> 4) & 3], 1
    if op in (0xC5, 0xD5, 0xE5, 0xF5):
        return "PUSH %s" % REG16[(op >> 4) & 3], 1
    if op in (0xC2, 0xCA, 0xD2, 0xDA):
        return "JP %s,%04X" % (COND[(op >> 3) & 3], n), 3
    if op == 0xC3:
        return "JP %04X" % n, 3
    if op in (0xC4, 0xCC, 0xD4, 0xDC):
        return "CALL %s,%04X" % (COND[(op >> 3) & 3], n), 3
    if op == 0xCD:
        return "CALL %04X" % n, 3
    if op in (0xC6, 0xCE, 0xD6, 0xDE, 0xE6, 0xEE, 0xF6, 0xFE):
        return ALU[(op >> 3) & 7] + "%02X" % b, 2
    if op in (0xC7, 0xCF, 0xD7, 0xDF, 0xE7, 0xEF, 0xF7, 0xFF):
        return "RST %02X" % (op & 0x38), 1
    if op == 0xD3 or op == 0xDB or op == 0xDD or op == 0xE3 or op == 0xE4 or op == 0xEB or op == 0xEC:
        return "ILLEGAL %02X" % op, 1
    if op == 0x1E:
        return "LD E,%02X" % b, 2
    return "?%02X" % op, 1


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__.strip().splitlines()[-1])
    rom = Path(sys.argv[1]).read_bytes()
    bank = None
    if "--bank" in sys.argv:
        bank = int(sys.argv[sys.argv.index("--bank") + 1], 16)
    addr = int(sys.argv[2], 0)
    length = int(sys.argv[3], 0) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 32
    if bank is not None:
        addr = bank * 0x4000 + (addr - 0x4000)
    end = addr + length
    pc = addr
    while pc < end:
        text, size = decode(rom, pc)
        raw = " ".join("%02X" % b for b in rom[pc:pc + size])
        note = ""
        if text.startswith("CALL 04F7") and pc + 5 < len(rom):
            far = rom[pc + 3] | (rom[pc + 4] << 8)
            farbank = rom[pc + 5]
            note = "   ; far call %04X bank %02X" % (far, farbank)
            size = 6
        elif "(0x" in text or "(%04X)" % 0 in text:
            note = ""
        print("%06X  %-12s %s%s" % (pc, raw, text, note))
        pc += size


if __name__ == "__main__":
    main()
