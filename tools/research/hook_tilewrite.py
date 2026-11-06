"""hook_tilewrite.py: find the text blitter by instrumenting the VRAM tile-write helper.

There is no debugger for GB here (PyBoy gives one PC sample per frame; mGBA's GDB stub is GBA-only), so the breakpoint
is built into the ROM: the helper at 0x0A64 is redirected to a trampoline in free bank-0 space that records the caller
and the tile index it was asked to write. Sampling that over a page of typing distinguishes the text blitter from the
other ~47 callers, because its tile value changes with every character.

Earlier attempts recorded only the caller's stack frame, which did not line up with any CALL - the helper is reached
through a dispatcher, so the saved address belongs to a grandparent frame. Recording the tile as well makes the
identification possible without resolving that.

Diagnostic ROM only; nothing here touches the real build.

    python -X utf8 tools/research/hook_tilewrite.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import disasm  # noqa: E402
import nd  # noqa: E402

BASE = ROOT / "build" / "topnd_en.gbc"
TRIAL = ROOT / "build" / "hooktrial.gbc"
OUT = ROOT / "work" / "hook"

HOOK_AT = 0x3F1F        # 225 free bytes of 0x00 in bank 0
TARGET = 0x0A64         # tile-write helper entry
RESUME = 0x0A67
SNAP = 0xC7F0           # caller lo, caller hi, tile


def st(addr):
    """LD (addr),A"""
    return bytes([0xEA, addr & 0xFF, (addr >> 8) & 0xFF])


HOOK = (
    st(SNAP + 2)                                 # the tile we were asked to write
    + bytes([0xF5, 0xE5])                        # PUSH AF / PUSH HL   (SP -= 4)
    + bytes([0xF8, 0x04, 0x7E]) + st(SNAP + 0)   # caller address low  (SP+4 after two pushes)
    + bytes([0x23, 0x7E]) + st(SNAP + 1)         # caller address high
    + bytes([0xE1, 0xF1])                        # POP HL / POP AF
    + bytes([0xCD, 0xFE, 0x0C])                  # the displaced CALL 0x0CFE
    + bytes([0xC3, RESUME & 0xFF, RESUME >> 8])
)
assert len(HOOK) <= 0x3FFF - HOOK_AT


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = bytearray(BASE.read_bytes())
    data[HOOK_AT:HOOK_AT + len(HOOK)] = HOOK
    data[TARGET:TARGET + 3] = bytes([0xC3, HOOK_AT & 0xFF, HOOK_AT >> 8])
    TRIAL.write_bytes(bytes(data))
    print(f"hook {len(HOOK)} bytes at {HOOK_AT:#06x}; {TARGET:#06x} -> JP {HOOK_AT:#06x}")

    pb = nd.new_emulator(TRIAL)
    nd.open_prologue(pb)
    pb.button_press("a")
    for _ in range(4):
        pb.tick(1, True)
    pb.button_release("a")

    seen = {}
    for _ in range(300):
        pb.tick(1, True)
        lo, hi, tile = pb.memory[SNAP], pb.memory[SNAP + 1], pb.memory[SNAP + 2]
        seen[(lo | (hi << 8), tile)] = seen.get((lo | (hi << 8), tile), 0) + 1
    pb.screen.image.save(OUT / "screen.png")
    pb.stop(save=False)

    callers = {}
    for (addr, tile), _ in seen.items():
        callers.setdefault(addr, set()).add(tile)
    print(f"{len(seen)} distinct (caller, tile) pairs, {len(callers)} distinct callers")
    for addr in sorted(callers, key=lambda a: -len(callers[a]))[:8]:
        tiles = sorted(callers[addr])
        print(f"   caller {addr:#06x}: {len(tiles)} tile(s) {[hex(t) for t in tiles[:10]]}")


if __name__ == "__main__":
    main()
