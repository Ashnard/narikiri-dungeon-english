"""read_mgba_state.py: extract RAM from an mGBA PNG-wrapped savestate.

mGBA stores savestates as a PNG whose `gbAs` chunk holds a zlib-compressed binary state. PyBoy cannot load that format,
but the state can still be read: decompress the chunk, then locate the text engine's buffer by its contents, so the last
dialogue the player saw is recoverable. That is how to see what was on screen when a room transition loaded a battle.

    python -X utf8 tools/read_mgba_state.py ../../work/topnd_en_final.ss1
"""
import argparse
import struct
import zlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402


def png_chunks(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("not a PNG")
    pos = 8
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        yield kind, body
        pos += 12 + length


def ascii_runs(blob, minimum=8):
    """Runs of bytes that are printable English text codes (0x20-0x5A).

    Zero bytes are deliberately excluded: a fresh WRAM bank is all zeros and would otherwise dominate the results, which
    is exactly what the first attempt at this measured.
    """
    out, start = [], None
    for i, b in enumerate(blob):
        ok = 0x20 <= b <= 0x5A
        if ok and start is None:
            start = i
        elif not ok and start is not None:
            if i - start >= minimum:
                out.append((start, blob[start:i]))
            start = None
    if start is not None and len(blob) - start >= minimum:
        out.append((start, blob[start:]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("state")
    ap.add_argument("--runs", type=int, default=12)
    args = ap.parse_args()

    path = Path(args.state)
    data = path.read_bytes()
    blob = None
    for kind, body in png_chunks(data):
        if kind in (b"gbAs", b"gbAs"):
            blob = zlib.decompress(body)
            print(f"{path.name}: {kind.decode()} chunk decompressed to {len(blob)} bytes")
            break
    if blob is None:
        raise SystemExit("no gbAs chunk found - not an mGBA GB savestate")

    # The text engine decodes into 0xC74A with the column counter at 0xC705. Rather than guess the field order of the
    # binary state, find candidate buffers by their content: printable codes are distinctive against 8K of graphics.
    runs = ascii_runs(blob)
    runs.sort(key=lambda r: -len(r[1]))
    print(f"{len(runs)} printable runs; longest {len(runs[0][1]) if runs else 0} bytes\n")
    for off, raw in runs[:args.runs]:
        text = cs.decode(raw.rstrip(b"\x00"), 0)
        print(f"  at {off:#07X} ({len(raw)} bytes): {text!r}")


if __name__ == "__main__":
    main()
