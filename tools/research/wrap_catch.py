"""wrap_catch.py: catch the frame where the 17th character wraps, then find the RAM byte it consulted.

Static searches have failed because the line limit is not a constant in the code. A different route: the prologue types
one character at a time into the BG map, so the moment line 2 receives its first tile is exactly the wrap decision.
Snapshotting WRAM either side of that frame gives the counters involved, and then the ROM can be searched for the
instruction that READS one of those addresses (`LD A,(nn)` = FA lo hi), which puts us at the comparison.

    python -X utf8 tools/research/wrap_catch.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import disasm  # noqa: E402
import nd  # noqa: E402

OUT = nd.ROOT / "work" / "catch"
LINE1, LINE2 = 14, 16
LEFT, RIGHT = 2, 20


def counts(pb):
    tm = pb.tilemap_background
    a = sum(1 for c in range(LEFT, RIGHT) if tm.tile_identifier(c, LINE1) not in (0x100, 0x00))
    b = sum(1 for c in range(LEFT, RIGHT) if tm.tile_identifier(c, LINE2) not in (0x100, 0x00))
    return a, b


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(disasm.ROM)
    nd.open_prologue(pb)
    # `open_prologue` settles, so page 1 is already drawn and nothing types afterwards. Advance to the next page and
    # watch THAT one being typed, which is where the wrap decision happens.
    pb.button_press("a")
    for _ in range(4):
        pb.tick(1, True)
    pb.button_release("a")

    prev = counts(pb)
    before = bytes(pb.memory[0xC000:0xE000])
    caught = False
    for frame in range(2000):
        pb.tick(1, True)
        cur = counts(pb)
        # line 2 gaining its first tile while line 1 is already full IS the wrap
        if cur[1] > prev[1] and prev[0] >= 15:
            after = bytes(pb.memory[0xC000:0xE000])
            print(f"wrap caught at frame {frame}: line1 {prev[0]}->{cur[0]}, line2 {prev[1]}->{cur[1]}")
            pb.screen.image.save(OUT / "frame.png")
            diff = [i for i in range(len(before)) if before[i] != after[i]]
            print(f"{len(diff)} WRAM bytes changed in that frame")
            data = disasm.ROM.read_bytes()
            for off in diff[:24]:
                addr = 0xC000 + off
                pattern = bytes([0xFA, addr & 0xFF, (addr >> 8) & 0xFF])   # LD A,(nn)
                hits, i = [], 0
                while True:
                    i = data.find(pattern, i)
                    if i < 0:
                        break
                    hits.append(i)
                    i += 1
                if hits:
                    print(f"   C{addr:04X}: {before[off]}->{after[off]}  read by LD A,(nn) at "
                          f"{[hex(h) for h in hits[:4]]}")
            caught = True
            break
        prev = cur
        before = bytes(pb.memory[0xC000:0xE000])
    if not caught:
        print("no wrap observed - the page may already have been fully drawn")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
