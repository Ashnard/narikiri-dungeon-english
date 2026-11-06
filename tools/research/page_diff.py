"""page_diff.py: what changes in RAM between two prologue pages?

Page 1 and page 2 are drawn from different strings. The bytes that change (and especially any 16-bit value that
looks like a banked ROM pointer) reveal the text cursor and the pointer table the game reads. 80 bytes changed in
WRAM0 at 0xC0D7, 26 in WRAM1-7, 12 in HRAM - small enough to inspect by hand.
"""
import nd

OUT = nd.ROOT / "work" / "textbuf"
OUT.mkdir(parents=True, exist_ok=True)

WINDOWS = {
    "wram0": (0xC000, 0xD000),
    "wram1_7": (0xD000, 0xE000),
    "hram": (0xFF80, 0xFFFF),
}


def snap(pb):
    return {k: (lo, bytes(pb.memory[lo:hi])) for k, (lo, hi) in WINDOWS.items()}


def main():
    pb = nd.new_emulator()
    nd.open_prologue(pb)
    nd.prologue_page(pb, 1)
    a = snap(pb)
    nd.prologue_page(pb, 2)
    b = snap(pb)

    lines = []
    for name in WINDOWS:
        lo, ba = a[name]
        _, bb = b[name]
        diff = [i for i in range(len(ba)) if ba[i] != bb[i]]
        lines.append(f"== {name}: {len(diff)} bytes differ")
        for d in diff:
            lines.append(f"  {lo + d:04X}: page1={ba[d]:02X} page2={bb[d]:02X}")
        # show the surrounding block for the first few diffs
        if diff:
            first = diff[0]
            start = max(0, first - 16) & 0xFFF0
            lines.append(f"  --- page1 @{lo + start:04X}")
            for row in range(0, 0x40, 16):
                off = start + row
                chunk = ba[off:off + 16]
                if chunk:
                    lines.append(f"    {lo + off:04X}: {' '.join(f'{c:02X}' for c in chunk)}")
            lines.append(f"  --- page2 @{lo + start:04X}")
            for row in range(0, 0x40, 16):
                off = start + row
                chunk = bb[off:off + 16]
                if chunk:
                    lines.append(f"    {lo + off:04X}: {' '.join(f'{c:02X}' for c in chunk)}")
        lines.append("")

    text = "\n".join(lines)
    (OUT / "page_diff.txt").write_text(text + "\n", encoding="utf-8")
    print(text[:6000])
    pb.stop(save=False)


if __name__ == "__main__":
    main()
