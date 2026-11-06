"""find_textbuf.py: locate the dialogue string in RAM while the prologue page 1 is on screen.

Why this works where earlier attempts failed: the on-screen line is
    ・・・子供には、おおきな
whose *byte* pattern is distinctive no matter what the codes are:
    b[0] == b[1] == b[2]      (three identical ellipsis glyphs)
    b[3..7] pairwise different, and different from b[0]
    b[8] == b[9]              (お お)
    b[10] != b[11]
Searching RAM for that shape finds the live text buffer without knowing the code table at all, and then
byte[i] <-> glyph[i] from the frame gives the code -> glyph pairs directly.
"""
from pathlib import Path

import numpy as np

import nd

OUT = nd.ROOT / "work" / "textbuf"
OUT.mkdir(parents=True, exist_ok=True)

# Line 1 of page 1, confirming 12 cells; line 2 is used as a cross-check.
LINE1 = "\u30fb\u30fb\u30fb\u5b50\u4f9b\u306b\u306f\u3001\u304a\u304a\u304d\u306a"
LINE2 = "\u304b\u308f\u306e\u3046\u305b\u3044\u304c\u3042\u308a\u307e\u3059\u3002"


def regions(pb):
    """Every RAM-ish window we can reach through the CPU address space."""
    out = {}
    for name, lo, hi in (
        ("wram0", 0xC000, 0xD000),
        ("wram1_7", 0xD000, 0xE000),
        ("cart", 0xA000, 0xC000),
        ("vram", 0x8000, 0xA000),
        ("hram", 0xFF80, 0xFFFF),
        ("oam", 0xFE00, 0xFEA0),
    ):
        try:
            out[name] = (lo, bytes(pb.memory[lo:hi]))
        except Exception as exc:  # noqa: BLE001
            print(f"  cannot read {name}: {exc}")
    return out


def shape_hits(buf):
    """Offsets where buf looks like LINE1's byte pattern."""
    hits = []
    for i in range(len(buf) - 12):
        b = buf[i:i + 12]
        if not (b[0] == b[1] == b[2]):
            continue
        if any(x == b[0] for x in b[3:8]):
            continue
        if len(set(b[3:8])) != 5:
            continue
        if b[8] != b[9]:
            continue
        if b[10] == b[11]:
            continue
        hi = sum(1 for x in b if x >= 0x80)
        if hi < 9:                       # kana line, must be mostly high bytes
            continue
        hits.append(i)
    return hits


def main():
    pb = nd.new_emulator()
    nd.open_prologue(pb)
    tiles = nd.prologue_page(pb, 1)
    arr = np.asarray(pb.screen.ndarray)
    print("page 1 tile row:", " ".join(f"{t:02X}" for t in tiles))

    regs = regions(pb)
    # also keep the frame for the record
    from PIL import Image
    pb.screen.image.resize((480, 432), Image.NEAREST).save(OUT / "page1.png")

    for name, (base, buf) in regs.items():
        hits = shape_hits(buf)
        if hits:
            print(f"\n{name}: {len(hits)} shape hits")
            for h in hits[:10]:
                run = buf[max(0, h - 8):h + 24]
                print(f"  @{base + h:04X}: {run.hex()}")
                print(f"  {' ' * 8} {nd_pretty(run)}")

    # fall back: any 12-byte mostly-high-byte run containing a triple
    print("\nsanity: does page 2 change anything? (its line 1 is ・・・子供は、おやゆ)")
    nd.prologue_page(pb, 2)
    regs2 = regions(pb)
    for name in regs:
        if name not in regs2:
            continue
        b1, b2 = regs[name][1], regs2[name][1]
        diff = [i for i in range(min(len(b1), len(b2))) if b1[i] != b2[i]]
        if diff and len(diff) < 200:
            print(f"  {name}: {len(diff)} bytes changed between page 1 and 2; "
                  f"first at {regs[name][0] + diff[0]:04X}")
    pb.stop(save=False)


def nd_pretty(run):
    return "".join(chr(c) if 32 <= c < 127 else "." for c in run)


if __name__ == "__main__":
    main()
