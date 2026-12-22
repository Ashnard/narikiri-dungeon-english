"""make_bps.py: package the build as a BPS patch, which - unlike IPS - can describe a larger output file.

The 4 MB build cannot be shipped as IPS: an IPS record carries no size field, so applying one can only overwrite bytes
in the file the player already has. BPS (byuu's format) carries the source size, the target size and CRCs of both, so a
2 MB dump can be patched into a 4 MB ROM and the result is verified by the applier.

Format, for reference:

    "BPS1"
    varint source-size, varint target-size, varint metadata-size, metadata
    actions, then uint32le source-crc32, target-crc32, patch-crc32

    every action is one varint, ((length - 1) << 2) | command:
    command 0  SourceRead: copy from the source at the current OUTPUT offset
    command 1  TargetRead: length literal bytes follow
    command 2  SourceCopy: signed varint moves the source cursor, then copy from it
    command 3  TargetCopy: signed varint moves the target cursor, then copy from it (may overlap the output end)

Varints are byuu's numbered form; signed values are stored as `(abs << 1) | sign`. Both cursors start at 0 and advance
with each copy. Specification: https://github.com/Alcaro/Flips/blob/master/bps_spec.md

Patches written before RC2 (Beta1-Beta42, RC1) used a private one-byte action layout that no standard patcher reads;
this module no longer reads them either (D52).

    python -X utf8 tools/make_bps.py                  # main VWF build -> dist/topnd_en.bps and verify
    python -X utf8 tools/make_bps.py --check dist/x.bps
    python -X utf8 tools/make_bps.py --target build/topnd_en_beta42.gbc --out dist/beta42.bps
"""
from __future__ import annotations

import argparse
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DUMP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en_vwf.gbc"
DEFAULT_OUT = ROOT / "dist" / "topnd_en.bps"


# ----------------------------------------------------------------------------- varint / int helpers

def write_varint(out: bytearray, data: int) -> None:
    if data < 0:
        raise ValueError("varint is unsigned")
    while True:
        x = data & 0x7F
        data >>= 7
        if data == 0:
            out.append(x | 0x80)
            return
        out.append(x)
        data -= 1


def read_varint(buf: bytes, pos: int) -> tuple[int, int]:
    data = 0
    shift = 1
    while True:
        x = buf[pos]
        pos += 1
        data += (x & 0x7F) * shift
        if x & 0x80:
            return data, pos
        shift <<= 7
        data += shift


def write_signed(out: bytearray, value: int) -> None:
    write_varint(out, (abs(value) << 1) | (1 if value < 0 else 0))


def read_signed(buf: bytes, pos: int) -> tuple[int, int]:
    raw, pos = read_varint(buf, pos)
    value = raw >> 1
    return (-value if raw & 1 else value), pos


def crc32(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


# ----------------------------------------------------------------------------- decoder (independent check)

def decode(patch: bytes, source: bytes) -> bytes:
    if patch[:4] != b"BPS1":
        raise ValueError("not a BPS patch")
    pos = 4
    source_size, pos = read_varint(patch, pos)
    target_size, pos = read_varint(patch, pos)
    metadata_size, pos = read_varint(patch, pos)
    pos += metadata_size
    payload_end = len(patch) - 12
    if payload_end < pos:
        raise ValueError("patch is truncated")

    if source_size != len(source):
        raise ValueError(f"patch expects a {source_size}-byte source, got {len(source)}")
    target = bytearray()
    source_pos = target_pos = 0
    while pos < payload_end:
        action, pos = read_varint(patch, pos)
        command, length = action & 3, (action >> 2) + 1
        if len(target) + length > target_size:
            raise ValueError("patch writes past the target size")
        if command == 0:
            if len(target) + length > len(source):
                raise ValueError("SourceRead runs past the end of the source")
            target += source[len(target):len(target) + length]
        elif command == 1:
            target += patch[pos:pos + length]
            pos += length
        elif command == 2:
            offset, pos = read_signed(patch, pos)
            source_pos += offset
            if source_pos < 0 or source_pos + length > len(source):
                raise ValueError("SourceCopy points outside the source")
            target += source[source_pos:source_pos + length]
            source_pos += length
        else:
            offset, pos = read_signed(patch, pos)
            target_pos += offset
            if not 0 <= target_pos < len(target):
                raise ValueError("TargetCopy points outside the output so far")
            for _ in range(length):                 # byte by byte: the copy may overlap itself
                target.append(target[target_pos])
                target_pos += 1

    if len(target) != target_size:
        raise ValueError(f"patch produced {len(target)} bytes, expected {target_size}")
    want_src, want_tgt, want_patch = (
        int.from_bytes(patch[payload_end:payload_end + 4], "little"),
        int.from_bytes(patch[payload_end + 4:payload_end + 8], "little"),
        int.from_bytes(patch[payload_end + 8:payload_end + 12], "little"),
    )
    if crc32(patch[:-4]) != want_patch:
        raise ValueError("patch CRC does not match")
    if crc32(source) != want_src:
        raise ValueError("source CRC does not match - this is not the expected dump")
    if crc32(bytes(target)) != want_tgt:
        raise ValueError("target CRC does not match")
    return bytes(target)


# ----------------------------------------------------------------------------- encoder

INDEX_KEY = 4
MAX_CANDIDATES = 64
SOURCE_READ_ENOUGH = 32     # an unmoved run this long is taken without searching for anything better


def match_length(a: bytes, p: int, b: bytes, i: int) -> int:
    """Length of the common run of a[p:] and b[i:], by doubling steps (a may be b: runs overlap freely)."""
    limit = min(len(a) - p, len(b) - i)
    length, step = 0, 16
    while length < limit:
        n = min(step, limit - length)
        if a[p + length:p + length + n] == b[i + length:i + length + n]:
            length += n
            step *= 2
        elif n == 1:
            break
        else:
            step = max(1, n // 2)
            limit = length + n - 1      # the difference is within these n bytes
    return length


def encode(source: bytes, target: bytes, metadata: bytes = b"") -> bytes:
    """Greedy delta: unmoved source bytes, else the longest source or earlier-output match, else literal bytes."""
    out = bytearray(b"BPS1")
    write_varint(out, len(source))
    write_varint(out, len(target))
    write_varint(out, len(metadata))
    out += metadata

    index: dict[bytes, list[int]] = {}
    if len(source) != len(target):      # a same-size patch (the QOL addon) only changes bytes in place
        for p in range(0, len(source) - INDEX_KEY + 1):
            places = index.setdefault(source[p:p + INDEX_KEY], [])
            if len(places) < MAX_CANDIDATES:
                places.append(p)

    target_index: dict[bytes, int] = {}            # last position of each 4-byte key already emitted
    source_pos = target_pos = 0
    literals = bytearray()

    def action(command: int, length: int) -> None:
        write_varint(out, ((length - 1) << 2) | command)

    def flush_literals() -> None:
        if literals:
            action(1, len(literals))
            out.extend(literals)
            literals.clear()

    i = 0
    while i < len(target):
        best_len = match_length(source, i, target, i) if i < len(source) else 0
        best_kind = "read"
        best_pos = i

        key = target[i:i + INDEX_KEY]
        if best_len < SOURCE_READ_ENOUGH and len(key) == INDEX_KEY:
            for p in index.get(key, ()):
                length = match_length(source, p, target, i)
                if length > best_len:
                    best_len, best_kind, best_pos = length, "source", p
            tp = target_index.get(key)
            if tp is not None:
                length = match_length(target, tp, target, i)
                if length > best_len:
                    best_len, best_kind, best_pos = length, "target", tp

        if best_len >= INDEX_KEY:
            flush_literals()
            if best_kind == "read":
                action(0, best_len)
            elif best_kind == "source":
                action(2, best_len)
                write_signed(out, best_pos - source_pos)
                source_pos = best_pos + best_len
            else:
                action(3, best_len)
                write_signed(out, best_pos - target_pos)
                target_pos = best_pos + best_len
            for k in range(i, i + best_len):
                target_index[target[k:k + INDEX_KEY]] = k
            i += best_len
        else:
            literals.append(target[i])
            target_index[key] = i
            i += 1
    flush_literals()

    out += crc32(source).to_bytes(4, "little")
    out += crc32(target).to_bytes(4, "little")
    out += crc32(bytes(out)).to_bytes(4, "little")
    return bytes(out)


# ----------------------------------------------------------------------------- CLI

def verify(patch_path: Path, source_path: Path = DUMP, target_path: Path = BUILD) -> str:
    patch = patch_path.read_bytes()
    source = source_path.read_bytes()
    result = decode(patch, source)
    target = target_path.read_bytes()
    if result != target:
        bad = [i for i in range(min(len(result), len(target))) if result[i] != target[i]]
        raise SystemExit(f"round trip differs from {target_path.name} in {len(bad)} bytes, first "
                         f"{[hex(b) for b in bad[:5]]}")
    return f"{patch_path.name}: {len(patch)} B, applies to {len(source)} B and yields {len(target)} B, byte-identical"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--source", default=str(DUMP))
    ap.add_argument("--target", default=str(BUILD))
    ap.add_argument("--check", metavar="PATCH", default=None)
    args = ap.parse_args()

    if args.check:
        print("== " + verify(Path(args.check), Path(args.source), Path(args.target)))
        return 0

    source = Path(args.source).read_bytes()
    target = Path(args.target).read_bytes()
    if len(target) < len(source):
        raise SystemExit("target is smaller than the source")
    patch = encode(source, target)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(patch)
    print("== " + verify(out, Path(args.source), Path(args.target)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
