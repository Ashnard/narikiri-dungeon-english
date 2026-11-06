"""textptr_solve.py: identify which WRAM word is the text engine's pointer to the page being drawn.

`wram_textptr.py` narrowed it to words that change between pages and land in 0x4000-0x7FFF, but without the bank that is
still 38 candidates. This resolves each candidate against the ROM: a page pointer must point at bytes that decode as
text, and (because pages are separated by 0x02) is usually preceded by 0x02 or is the start of a string. Words that
survive that test across two different pages are the pointer.

    python -X utf8 tools/research/textptr_solve.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import nd  # noqa: E402

STATES = nd.ROOT / "work" / "states"
ROM = nd.ROOT / "build" / "topnd_en.gbc"


def wram(pb):
    return bytes(pb.memory[0xC000:0xE000])


def page_starts_at(data, bank, addr):
    """True when `addr` looks like the start of a page inside a string in `bank`."""
    if not 0x4000 <= addr <= 0x7FFF:
        return False
    off = bank * 0x4000 + (addr - 0x4000)
    if off + 4 >= len(data):
        return False
    run = data[off:off + 40]
    run = run.split(b"\x00")[0]
    if len(run) < 3:
        return False
    if not cs.plausible_text(run):
        return False
    # a page begins either at a string start (previous byte 0x00) or right after a page break
    return off == 0 or data[off - 1] in (0x00, 0x02)


def main():
    data = ROM.read_bytes()
    pb = nd.new_emulator(ROM)
    with open(STATES / "gameplay_en.state", "rb") as fh:
        pb.load_state(fh)
    nd.settle(pb, max_rounds=30)

    first = wram(pb)
    nd.press(pb, "a")
    nd.settle(pb, max_rounds=30)
    second = wram(pb)

    hits = {}
    for i in range(len(first) - 1):
        if first[i] == second[i] and first[i + 1] == second[i + 1]:
            continue
        for snapshot, label in ((first, "page1"), (second, "page2")):
            word = snapshot[i] | (snapshot[i + 1] << 8)
            if not 0x4000 <= word <= 0x7FFF:
                continue
            for bank in cs.TEXT_BANKS:
                if page_starts_at(data, bank, word):
                    hits.setdefault((i, bank), set()).add(word)
                    break

    print("WRAM words that look like a page pointer (offset, bank) -> addresses seen:")
    for (off, bank), words in sorted(hits.items()):
        printable = ", ".join(f"{w:#06x}" for w in sorted(words))
        print(f"   W{off:#06x} (C{off + 0xC000:04X}) bank {bank:2d}: {printable}")

    # show the strongest candidates: same offset valid for two different pages
    strong = {k: v for k, v in hits.items() if len(v) >= 2}
    print(f"\n{len(strong)} offset(s) resolved on BOTH pages")
    for (off, bank), words in sorted(strong.items()):
        for w in sorted(words):
            text = cs.decode(data[bank * 0x4000 + (w - 0x4000):][:40].split(b"\x00")[0], 0)
            print(f"   C{off + 0xC000:04X} bank {bank:2d} {w:#06x} -> {text[:44]!r}")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
