"""wram_textptr.py: find the pointer the text engine uses for the page it is drawing.

A variable-width renderer needs to know where the page's characters come from, so it can composite a whole line at a
time instead of blitting one tile per character. The engine must hold that pointer in RAM. This dumps WRAM with one
message page on screen, advances one page, dumps again, and reports the 16-bit words that changed and that look like a
ROM-window address (0x4000-0x7FFF), which is where text lives when its bank is mapped.

    python -X utf8 tools/research/wram_textptr.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

STATES = nd.ROOT / "work" / "states"
OUT = nd.ROOT / "work" / "textptr"


def wram(pb):
    return bytes(pb.memory[0xC000:0xE000])


def looks_like_window_word(value):
    return 0x4000 <= value <= 0x7FFF


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(nd.ROOT / "build" / "topnd_en.gbc")
    with open(STATES / "gameplay_en.state", "rb") as fh:
        pb.load_state(fh)
    nd.settle(pb, max_rounds=30)

    first = wram(pb)
    pb.screen.image.save(OUT / "page1.png")
    nd.press(pb, "a")
    nd.settle(pb, max_rounds=30)
    second = wram(pb)
    pb.screen.image.save(OUT / "page2.png")

    changed = [i for i in range(len(first)) if first[i] != second[i]]
    print(f"{len(changed)} WRAM bytes changed between the two pages")

    # words that changed and point into the ROM window
    hits = []
    for i in changed:
        for lo_i in (i - 1, i):
            if not 0 <= lo_i < len(first) - 1:
                continue
            before = first[lo_i] | (first[lo_i + 1] << 8)
            after = second[lo_i] | (second[lo_i + 1] << 8)
            if looks_like_window_word(after) and before != after:
                hits.append((lo_i, before, after))
    seen = set()
    print("candidate ROM-window pointers (address, before, after):")
    for lo_i, before, after in hits:
        if lo_i in seen:
            continue
        seen.add(lo_i)
        print(f"   C{lo_i:03X}  {before:#06x} -> {after:#06x}")
    print(f"\n{len(seen)} candidate(s); screenshots in {OUT}")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
