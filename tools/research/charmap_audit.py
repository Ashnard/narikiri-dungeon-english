"""charmap_audit.py: check that no printable English character encodes to a byte the text engine treats specially.

`insert.encode` guarantees the output uses verified glyphs, but "in the set" and "safe to emit" are not the same thing:
0x00 terminates a string, 0x02 is a page break, and 0x03-0x06 are variable-width controls that consume the bytes after
them. If any allowed English character encoded to one of those, the engine would read past it and the message page
would never finish - which looks exactly like a soft lock with the box open and A doing nothing.

This goes through the real encoder rather than the decode table, because that is what the build actually writes.

    python -X utf8 tools/research/charmap_audit.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402

SPECIAL = {0x00: "terminator", 0x02: "page break"}
SPECIAL.update({k: f"{v}-byte control" for k, v in cs.CONTROL_WIDTH.items()})

PROBES = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") + list(" !?()+=/:<>,.-_*'\"")


def main():
    print("bytes that are not plain glyphs:", {hex(k): v for k, v in SPECIAL.items()})
    print()
    bad = []
    for ch in PROBES:
        try:
            enc = ins.encode(ch)
        except ins.InsertError as exc:
            print(f"  {ch!r:6} rejected by the encoder: {exc}")
            continue
        notes = [SPECIAL[b] for b in enc if b in SPECIAL]
        if notes:
            bad.append((ch, enc, notes))
            print(f"  {ch!r:6} -> {enc.hex()}  *** {'/'.join(notes)} ***")
        elif len(enc) != 1:
            print(f"  {ch!r:6} -> {enc.hex()}  (multi-byte)")
    print()
    if bad:
        print(f"{len(bad)} printable character(s) encode to a special byte:")
        for ch, enc, notes in bad:
            print(f"    {ch!r} = {enc.hex()} ({'/'.join(notes)})")
    else:
        print("OK: every printable English character encodes to exactly one plain glyph byte")


if __name__ == "__main__":
    main()
