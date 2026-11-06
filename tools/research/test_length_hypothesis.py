"""test_length_hypothesis.py: is the culprit a length/prefix problem rather than the wording?

The original bytes at 0x0A0000 start with 0x28, which our translation overwrote. If the owner of that slot depends on its
exact byte length (or on that leading byte), a shorter string breaks it and a full-length one should not.

Three variants are compared with the instability oracle:
  A  a translation that exactly fills the 18-byte slot
  B  the current short translation (expected buggy)
  C  the address left untouched (expected stable)

    python -X utf8 tools/research/test_length_hypothesis.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import bisect_route as br  # noqa: E402
import blank_harness as bh  # noqa: E402
import insert  # noqa: E402

OUTDIR = ROOT / "work" / "bisect"
ADDR = 0x0A0000


def build_with(addr, english, out_path):
    data = bh.ORIGINAL.read_bytes()
    rows = [r for r in insert.load_translations() if r[2] != addr]
    rows.append((f"override:{addr:#x}", 0, addr, None, english))
    buf, _ = insert.apply(data, rows)
    insert.fix_checksum(buf)
    Path(out_path).write_bytes(bytes(buf))
    enc = insert.encode(english)
    print(f"  {out_path.name}: {len(enc)} bytes (slot 18) {english!r}")


def main():
    # exactly 18 encoded bytes: {04D9} costs 2, so 16 plain characters
    full = "{04D9} HELLO THERE OK."
    short = "{04D9} SAYS HELLO.|"

    p = OUTDIR / "len_full.gbc"
    build_with(ADDR, full, p)
    r = br.test_build(p)
    print(f"A full-length translation: worst_blank={r['worst_blank']:3d} screens={len(r['hashes'])} "
          f"{'STABLE' if not r['buggy'] else 'BUGGY'}")

    p = OUTDIR / "len_short.gbc"
    build_with(ADDR, short, p)
    r = br.test_build(p)
    print(f"B short translation:       worst_blank={r['worst_blank']:3d} screens={len(r['hashes'])} "
          f"{'STABLE' if not r['buggy'] else 'BUGGY'}")

    p = OUTDIR / "len_none.gbc"
    data = bh.ORIGINAL.read_bytes()
    rows = [r for r in insert.load_translations() if r[2] != ADDR]
    buf, _ = insert.apply(data, rows)
    insert.fix_checksum(buf)
    p.write_bytes(bytes(buf))
    r = br.test_build(p)
    print(f"C untranslated:            worst_blank={r['worst_blank']:3d} screens={len(r['hashes'])} "
          f"{'STABLE' if not r['buggy'] else 'BUGGY'}")


if __name__ == "__main__":
    main()
