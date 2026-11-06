"""find_glyphbase.py: locate the code that turns a character code into a tile index.

Measured from the prologue's tile map: the 18-character test string drew as tiles 0xE0..0xEF for characters 'A'..'P',
so the engine maps `code -> code + 0x9F`. Finding the instruction that performs that addition puts us inside the text
blitter, and the line-wrap test must be a few instructions away - which is a far better lead than searching for the
value 16, since 0x10 appears everywhere and 0x9F is distinctive.

    python -X utf8 tools/research/find_glyphbase.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import disasm  # noqa: E402

PATTERNS = {
    "ADD A,0x9F (C6 9F)": bytes([0xC6, 0x9F]),
    "SUB 0x9F   (D6 9F)": bytes([0xD6, 0x9F]),
    "AND 0x9F   (E6 9F)": bytes([0xE6, 0x9F]),
    "CP 0x9F    (FE 9F)": bytes([0xFE, 0x9F]),
    "LD A,0x9F  (3E 9F)": bytes([0x3E, 0x9F]),
}


def main():
    data = disasm.ROM.read_bytes()
    for name, pat in PATTERNS.items():
        hits, i = [], 0
        while True:
            i = data.find(pat, i)
            if i < 0:
                break
            hits.append(i)
            i += 1
        print(f"\n{name}: {len(hits)} hit(s)")
        for h in hits[:8]:
            bank = h // 0x4000
            cpu = 0x4000 + (h % 0x4000)
            print(f"  {h:06X} [bank {bank:2d}] {cpu:#06x}")
            pc = max(0, h - 12)
            while pc <= h + 3:
                length, text = disasm.instr(data, pc)
                mark = " <== here" if pc == h else ""
                print(f"     {pc:06X}  {data[pc:pc + length].hex(' '):<9} {text}{mark}")
                pc += max(1, length)


if __name__ == "__main__":
    main()
