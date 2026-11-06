"""wrap_bulk.py: find the wrap constant by experiment instead of by pattern.

Bulk-patching every `CP 16` (and separately every `LD A,16` / `SUB 16`) to 18 is a diagnostic: if the prologue test
string "ABCDEFGHIJKLMNOPQR" suddenly fits on one line, the wrap constant is somewhere in that set, and the set can then
be bisected. Patching many sites at once is unsafe for a real build but perfectly fine for a probe.

The prologue types at boot, so the check needs no navigation.

    python -X utf8 tools/research/wrap_bulk.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

BASE_ROM = ROOT / "build" / "topnd_en.gbc"
TRIAL = ROOT / "build" / "wraptrial.gbc"
OUT = ROOT / "work" / "wrap"

PATTERNS = {
    "cp16": (bytes([0xFE, 0x10]), bytes([0xFE, 0x12])),
    "lda16": (bytes([0x3E, 0x10]), bytes([0x3E, 0x12])),
    "sub16": (bytes([0xD6, 0x10]), bytes([0xD6, 0x12])),
    # the box is 20 tiles with a 2-column margin, so a limit of 16 could be derived from 0x14 or sit at 0x12/0x13
    "cp14": (bytes([0xFE, 0x14]), bytes([0xFE, 0x16])),
    "lda14": (bytes([0x3E, 0x14]), bytes([0x3E, 0x16])),
    "cp13": (bytes([0xFE, 0x13]), bytes([0xFE, 0x15])),
    "lda13": (bytes([0x3E, 0x13]), bytes([0x3E, 0x15])),
    "cp12": (bytes([0xFE, 0x12]), bytes([0xFE, 0x14])),
    # the wrap may be a PIXEL limit rather than a character count: 16 chars * 8 px = 128 = 0x80
    "cp80": (bytes([0xFE, 0x80]), bytes([0xFE, 0x90])),
    "sub80": (bytes([0xD6, 0x80]), bytes([0xD6, 0x90])),
    "lda80": (bytes([0x3E, 0x80]), bytes([0x3E, 0x90])),
    "cp90": (bytes([0xFE, 0x90]), bytes([0xFE, 0xA0])),
    "sub90": (bytes([0xD6, 0x90]), bytes([0xD6, 0xA0])),
    # a copy loop bound is at least as likely as a comparison: LD BC,0x0010, or a register loaded with 16
    "bc16": (bytes([0x01, 0x10, 0x00]), bytes([0x01, 0x12, 0x00])),
    "ldb16": (bytes([0x06, 0x10]), bytes([0x06, 0x12])),
    "ldc16": (bytes([0x0E, 0x10]), bytes([0x0E, 0x12])),
    "lde16": (bytes([0x1E, 0x10]), bytes([0x1E, 0x12])),
    "ldd16": (bytes([0x16, 0x10]), bytes([0x16, 0x12])),
    "ldh16": (bytes([0x26, 0x10]), bytes([0x26, 0x12])),
}


def line1_text(pb):
    """The characters on the first dialogue line, read as raw tile indices (enough to see a wrap move)."""
    tm = pb.tilemap_background
    return [tm.tile_identifier(c, 14) for c in range(2, 20)]


def trial(name, old, new):
    data = bytearray(BASE_ROM.read_bytes())
    count = 0
    i = 0
    width = len(old)                      # splice exactly as many bytes as were matched, or the ROM changes length
    while True:
        i = data.find(old, i)
        if i < 0:
            break
        data[i:i + width] = new
        count += 1
        i += width
    if not count:
        return name, 0, None
    TRIAL.write_bytes(bytes(data))
    pb = nd.new_emulator(TRIAL)
    nd.open_prologue(pb)
    nd.settle(pb, max_rounds=40)
    tiles = line1_text(pb)
    OUT.mkdir(parents=True, exist_ok=True)
    pb.screen.image.save(OUT / f"{name}.png")
    pb.stop(save=False)
    return name, count, tiles


def main():
    # baseline: how the unpatched test ROM draws line 1
    pb = nd.new_emulator(BASE_ROM)
    nd.open_prologue(pb)
    nd.settle(pb, max_rounds=40)
    base = line1_text(pb)
    OUT.mkdir(parents=True, exist_ok=True)
    pb.screen.image.save(OUT / "baseline.png")
    pb.stop(save=False)
    print("baseline line 1 tiles:", base)

    for name, (old, new) in PATTERNS.items():
        name, count, tiles = trial(name, old, new)
        if not count:
            print(f"{name}: no occurrences")
            continue
        same = tiles == base
        print(f"{name}: patched {count} site(s); line 1 {'UNCHANGED' if same else 'CHANGED'}")
        if not same:
            print(f"    {tiles}")


if __name__ == "__main__":
    main()
