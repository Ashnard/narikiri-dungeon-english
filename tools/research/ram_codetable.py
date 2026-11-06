"""ram_codetable.py: find the live code -> glyph-index table in RAM.

The table must contain a run of 95 consecutively increasing entries at offsets 0x20..0x7E, because ASCII codes are
identity characters and the ROM font sheet keeps the Latin glyphs in one contiguous block. Searching runtime RAM for
that run finds the table even though its ROM copy may be compressed or built at boot.

    python -X utf8 ram_codetable.py
"""
from pathlib import Path

import nd

OUT = nd.ROOT / "work" / "fonthunt"
OUT.mkdir(parents=True, exist_ok=True)

WINDOWS = [("wram0", 0xC000, 0xD000), ("wramx", 0xD000, 0xE000),
           ("cart", 0xA000, 0xC000), ("hram", 0xFF80, 0xFFFF)]


def increasing_runs(buf, minlen):
    runs, i, n = [], 0, len(buf)
    while i < n - 1:
        j = i
        while j < n - 1 and buf[j + 1] == ((buf[j] + 1) & 0xFF):
            j += 1
        if j - i + 1 >= minlen:
            runs.append((i, j - i + 1))
        i = j + 1 if j > i else i + 1
    return runs


def main():
    pb = nd.new_emulator()
    nd.open_prologue(pb)
    nd.prologue_page(pb, 1)

    found = []
    for name, lo, hi in WINDOWS:
        try:
            buf = bytes(pb.memory[lo:hi])
        except Exception as exc:  # noqa: BLE001
            print(f"skip {name}: {exc}")
            continue
        for start, length in increasing_runs(buf, 90):
            found.append((name, lo + start, length, buf))
    pb.stop(save=False)

    print(f"{len(found)} candidate runs")
    for name, addr, length, buf in found[:20]:
        idx = addr - dict((n, l) for n, l, _ in WINDOWS)[name]
        base_guess = addr - 0x20
        print(f"  {name} run @{addr:04X} len {length}")
        print(f"     as codes 0x20..0x7E -> table base {base_guess:04X}")
        if base_guess >= dict((n, l) for n, l, _ in WINDOWS)[name]:
            t = buf[base_guess - dict((n, l) for n, l, _ in WINDOWS)[name]:][:0x100]
            if len(t) >= 0x100:
                for row in range(0, 0x100, 16):
                    print(f"       {row:02X}: {' '.join(f'{c:02X}' for c in t[row:row + 16])}")


if __name__ == "__main__":
    main()
