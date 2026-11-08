"""make_ips.py: package the build as an IPS patch against the Japanese dump.

Players cannot be handed a patched ROM, so the release artifact is a patch: this writes the diff from `rom/<dump>` to
`build/topnd_en.gbc` as an IPS file, and verifies it by applying it back with an independent applier and comparing the
result byte for byte with the build.

IPS specifics that matter here:

  * a record is `offset_hi offset_mid offset_lo size_hi size_lo data`, so offsets are 24-bit - fine for a 2 MB ROM,
    and the format simply cannot express anything past 16 MB;
  * a record may not *straddle* 0x10000, so runs are split on that boundary as well as on gaps;
  * untouched bytes cost nothing, so coalescing runs separated by a few identical bytes trades a few wasted bytes for a
    much smaller header count. `--gap` sets that threshold (0 = only true contiguous changes).

    python -X utf8 tools/make_ips.py                      # write dist/topnd_en_beta3.ips and verify it
    python -X utf8 tools/make_ips.py --gap 4 --out dist/x.ips
    python -X utf8 tools/make_ips.py --check dist/topnd_en_beta3.ips   # verify an existing patch only
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DUMP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"
DEFAULT_OUT = ROOT / "dist" / "topnd_en_beta3.ips"

MAGIC = b"PATCH"
EOF = b"EOF"


class IpsError(Exception):
    pass


def runs(source, target, gap=8):
    """Yield (offset, bytes) for every region of `target` that differs from `source`."""
    if len(source) != len(target):
        raise IpsError(f"size mismatch: dump {len(source)}, build {len(target)}")
    diff = [i for i in range(len(target)) if source[i] != target[i]]
    if not diff:
        raise IpsError("the files are identical - nothing to patch")
    start = prev = diff[0]
    out = []
    for i in diff[1:]:
        if i - prev - 1 > gap:              # a bigger gap than `gap` starts a new record
            out.append((start, bytes(target[start:prev + 1])))
            start = i
        prev = i
    out.append((start, bytes(target[start:prev + 1])))

    # split records that straddle a 64 KB boundary, which the format cannot encode
    split = []
    for off, data in out:
        while off // 0x10000 != (off + len(data) - 1) // 0x10000:
            cut = 0x10000 - (off % 0x10000)
            split.append((off, data[:cut]))
            off, data = off + cut, data[cut:]
        split.append((off, data))
    return split


def encode(records):
    out = bytearray(MAGIC)
    for off, data in records:
        if off > 0xFFFFFF:
            raise IpsError(f"offset {off:#x} does not fit IPS's 24-bit field")
        if not 1 <= len(data) <= 0xFFFF:
            raise IpsError(f"record at {off:#x} has {len(data)} bytes")
        out += bytes([(off >> 16) & 0xFF, (off >> 8) & 0xFF, off & 0xFF,
                      (len(data) >> 8) & 0xFF, len(data) & 0xFF])
        out += data
    out += EOF
    return bytes(out)


def apply_ips(patch, base):
    """Independent applier: parse the patch the way a patcher does and rebuild the target."""
    if patch[:5] != MAGIC:
        raise IpsError("missing PATCH header")
    image = bytearray(base)
    i = 5
    records = 0
    while i < len(patch):
        if patch[i:i + 3] == EOF:
            break
        off = (patch[i] << 16) | (patch[i + 1] << 8) | patch[i + 2]
        size = (patch[i + 3] << 8) | patch[i + 4]
        if size == 0:                        # RLE extension, not used by this tool
            raise IpsError("RLE records are not produced by make_ips.py")
        data = patch[i + 5:i + 5 + size]
        if off + size > len(image):
            raise IpsError(f"record at {off:#x}+{size} runs past the end of the ROM")
        image[off:off + size] = data
        records += 1
        i += 5 + size
    if records == 0:
        raise IpsError("no records")
    return bytes(image), records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--gap", type=int, default=8)
    ap.add_argument("--check", default=None, help="verify an existing IPS against dump+build")
    args = ap.parse_args()

    dump = DUMP.read_bytes()
    build = BUILD.read_bytes()
    if not BUILD.is_file():
        raise SystemExit("no build - run tools/build.py first")
    if len(build) > len(dump):
        raise SystemExit(
            f"the build is {len(build)} bytes but the dump is {len(dump)}: IPS records carry no size, so an IPS patch "
            f"can only overwrite bytes in a file the player already has - it cannot grow a 2 MB dump into this build. "
            f"Use tools/make_bps.py instead (D27).")

    if args.check:
        patch = Path(args.check).read_bytes()
    else:
        if not DUMP.is_file():
            raise SystemExit(f"no dump at {DUMP}")
        records = runs(dump, build, args.gap)
        patch = encode(records)
        out = Path(args.out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(patch)
        changed = sum(len(d) for _, d in records)
        print(f"== wrote {out.relative_to(ROOT)}: {len(patch)} bytes, {len(records)} records, "
              f"{changed} ROM bytes covered (gap {args.gap})")

    result, records = apply_ips(patch, dump)
    same = result == build
    print(f"== patch applies to the dump: {records} records, result == build: {same}")
    if not same:
        bad = [i for i in range(len(build)) if result[i] != build[i]]
        raise SystemExit(f"patched ROM differs from the build in {len(bad)} bytes, first {[hex(b) for b in bad[:5]]}")
    import hashlib
    print(f"== patched ROM SHA-1 {hashlib.sha1(result).hexdigest().upper()}")


if __name__ == "__main__":
    main()
