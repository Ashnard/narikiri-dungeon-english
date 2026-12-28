"""Exercise every fixed-label upload through the game's 0959 routine in PyBoy."""
import argparse
from pathlib import Path
import sys
import nd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import label_tiles as labels
import vwf_rom_harness as h
from menu_labels import PAGES, RESERVED


def run(rom):
    classic = (ROOT / "build/topnd_en.gbc").read_bytes()
    font = labels.Font(h.font_tables(h.font.MENU))
    pb = nd.new_emulator(rom)
    mem = pb.memory
    count = stressed = 0
    failures = []
    try:
        pb.tick(600, False)
        for page in PAGES:
            at = page["list"]
            pictures, cells, _ = labels.lay_out(classic, font, page)
            # Poison every expected picture before calling the original uploader.
            # This catches missed uploads even when two screens share a label.
            for tile in pictures:
                dest = labels.tile_address(tile)
                mem[dest:dest+16] = bytes([0x55])*16
            program = bytes([0x21, at & 255, 0x40 | (at >> 8 & 63),
                             0xcd, 0xf7, 0x04, 0x59, 0x09, at >> 14, 0xcd, 0xf9, 0x0d, 0x18, 0xfe])
            mem[0xcf00:0xcf00+len(program)] = program
            pb.register_file.PC = 0xcf00
            pb.tick(25, False)
            if pb.register_file.PC != 0xcf0c:
                raise RuntimeError((page["name"], hex(pb.register_file.PC)))
            # Stress the complete reserved envelope with the game's own
            # variable-width writer. Bank 9:7AF0 is the DUMMY item name.
            # Use multiple bounded writes, including right-hand blank padding.
            before = {t: bytes(mem[labels.tile_address(t):labels.tile_address(t)+16]) for t in pictures}
            for low, high in RESERVED[page["name"]]:
                for tile in range(low, high+1, 8):
                    width = min(8, high+1-tile)
                    dest = labels.tile_address(tile)
                    mem[dest:dest+16] = bytes([0x55])*16
                    code = bytes.fromhex("3e 09 cd d9 06 11") + bytes([0xF5-min(5, width)])
                    code += bytes.fromhex("7a 3e 20 e0 d0 3e") + bytes([tile])
                    code += bytes.fromhex("ea 00 c7 3e") + bytes([width])
                    code += bytes.fromhex("cd 36 12 cd f9 0d 18 fe")
                    mem[0xcf00:0xcf00+len(code)] = code
                    pb.register_file.PC = 0xcf00
                    pb.tick(4, False)
                    if pb.register_file.PC != 0xcf00 + len(code) - 2 or mem[0xc700] != tile + width:
                        raise RuntimeError((page["name"], hex(tile), width, hex(mem[0xc700])))
                    if bytes(mem[dest:dest+16]) == bytes([0x55])*16:
                        raise RuntimeError((page["name"], hex(tile), "no dynamic upload"))
                    stressed += 1
            wrong = []
            for tile, expected in pictures.items():
                dest = labels.tile_address(tile)
                if before[tile] != expected or bytes(mem[dest:dest+16]) != expected:
                    wrong.append(f"{tile:02X}")
            if wrong:
                failures.append((page["name"], wrong))
            count += len(pictures)
            print(page["name"], len(cells), "cells,", len(pictures), "pictures,", len(wrong), "mismatches")
    finally:
        pb.stop(save=False)
    print(rom.name, len(PAGES), "pages,", count, "pictures,", stressed, "writer calls", failures)
    return not failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("versions", nargs="*", default=["vwf"])
    args = parser.parse_args()
    raise SystemExit(not all(run(ROOT / "build" / f"topnd_en_{v}.gbc") for v in args.versions))
