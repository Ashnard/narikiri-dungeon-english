#!/usr/bin/env python3
"""extract_state.py: pull the raw GB savestate out of an mGBA state or video log.

mGBA wraps its GB savestate (exactly 0x11800 bytes) two ways:
  * an .ssN file  - a PNG whose `gbAs` chunk holds the zlib-compressed state;
  * an .mvl file  - a `mVL\\0` header, then at 0x20 the same zlib-compressed state.
libmgba's loadState wants the decompressed blob, which is what this writes.

    python3 extract_state.py INPUT.ss3 OUTPUT.bin
"""
import struct
import sys
import zlib

MAGIC_PNG = b"\x89PNG\r\n\x1a\n"
MAGIC_MVL = b"mVL\0"
STATE_SIZE = 0x11800


def from_png(data):
    pos = 8
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        if kind == b"gbAs":
            return zlib.decompress(body)
        pos += 12 + length
    raise SystemExit("no gbAs chunk - not an mGBA GB savestate")


def from_mvl(data):
    if data[:4] != MAGIC_MVL:
        raise SystemExit("not an mGBA movie")
    return zlib.decompressobj().decompress(data[0x20:])


def main():
    src, dst = sys.argv[1], sys.argv[2]
    data = open(src, "rb").read()
    if data[:8] == MAGIC_PNG:
        state = from_png(data)
    else:
        state = from_mvl(data)
    open(dst, "wb").write(state)
    ok = "OK" if len(state) == STATE_SIZE else f"UNEXPECTED (want {STATE_SIZE})"
    print(f"{src}: {len(state)} bytes {ok} -> {dst}")


if __name__ == "__main__":
    main()
