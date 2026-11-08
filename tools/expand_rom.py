"""expand_rom.py: grow the built image to 4 MB and say so in the cartridge header.

The renderer's executor wants a bank of its own (0x80), which a 2 MB image does not have. Growing is safe: every byte
of the original ROM keeps its offset, new banks are appended, and the only header field that changes is the ROM size
byte. MBC5's bank register is nine bits wide, so bank 0x80 is legal on the real cartridge type (0x1B).

    python -X utf8 tools/expand_rom.py [build/topnd_en.gbc] [--size 4]

The global checksum is left to build.py, which fixes it after every step has run.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIZE_BYTE = 0x0148


def size_code(total: int) -> int:
    """The header's ROM-size code for a power-of-two size in bytes."""
    for code, limit in enumerate((0x8000, 0x10000, 0x20000, 0x40000, 0x80000, 0x100000, 0x200000, 0x400000,
                                  0x800000)):
        if total <= limit:
            return code
    raise SystemExit(f"{total} bytes is larger than the header can describe")


def apply(image: bytearray, megabytes: int = 4) -> None:
    """Grow `image` in place to `megabytes`, padding with zeroes, and update the header size byte."""
    total = megabytes * 1024 * 1024
    if len(image) > total:
        raise SystemExit(f"image is already {len(image)} bytes, larger than {megabytes} MB")
    if len(image) < total:
        image.extend(b"\x00" * (total - len(image)))
    image[SIZE_BYTE] = size_code(total)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", nargs="?", default=str(ROOT / "build" / "topnd_en.gbc"))
    ap.add_argument("--size", type=int, default=4, help="target size in MB")
    args = ap.parse_args()
    path = Path(args.rom)
    image = bytearray(path.read_bytes())
    before = len(image)
    apply(image, args.size)
    path.write_bytes(bytes(image))
    print(f"== expanded {path.name} {before} -> {len(image)} bytes (header size code {image[SIZE_BYTE]:#04x})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
