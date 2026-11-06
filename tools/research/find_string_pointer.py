"""find_string_pointer.py: locate the WRAM variable that holds the address of the string being displayed.

The room description is a known string at file 0x09C57C, which is bank 39, CPU address 0x457C. When that message is on
screen the engine must hold that address somewhere in RAM - as a 16-bit CPU pointer (7C 45), as a 24-bit file address
(7C C5 09), or as a pair of bytes with the bank stored separately. Finding where it lives gives a variable that can then
be read while ANY message is displayed, including the chest message whose ROM address is unknown.

    python -X utf8 tools/research/find_string_pointer.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

TARGET_FILE = 0x09C57C          # "THE {04D9} ROOM IS FULL OF STUFF." in the build
BANK = TARGET_FILE // 0x4000
CPU_ADDR = 0x4000 + (TARGET_FILE - BANK * 0x4000)


def walk(pb, button, frames=18):
    pb.button_press(button.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(6):
        pb.tick(1, True)


def scan(pb, tag):
    needle16 = bytes([CPU_ADDR & 0xFF, CPU_ADDR >> 8])            # 7C 45
    needle24 = bytes([TARGET_FILE & 0xFF, (TARGET_FILE >> 8) & 0xFF, (TARGET_FILE >> 16) & 0xFF])
    hits = []
    for addr in range(0xC000, 0xE000):
        b = pb.memory[0, addr]
        if b != needle16[0]:
            continue
        if pb.memory[0, addr + 1] == needle16[1]:
            hits.append((addr, "16-bit", needle16.hex()))
        if pb.memory[0, addr + 1] == needle24[1] and pb.memory[0, addr + 2] == needle24[2]:
            hits.append((addr, "24-bit", needle24.hex()))
    print(f"{tag}: bank={BANK} cpu={CPU_ADDR:#06X} -> {len(hits)} pointer hits")
    for addr, kind, val in hits[:20]:
        ctx = bytes(pb.memory[0, addr - 2 + i] for i in range(8)).hex()
        print(f"   {addr:#06X} {kind} {val}  context {ctx}")
    return hits


def main():
    pb = nd.new_emulator(Path(ROOT / "build" / "topnd_en.gbc"))
    with open(ROOT / "work" / "repro" / "after_intro.state", "rb") as fh:
        pb.load_state(fh)

    for _ in range(4):
        walk(pb, "down")
    for _ in range(10):
        walk(pb, "left")

    scan(pb, "before the message")
    nd.press(pb, "a")
    for _ in range(60):
        pb.tick(1, True)
    pb.screen.image.save(ROOT / "work" / "chest" / "pointer_scene.png")
    scan(pb, "while the message is drawn")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
