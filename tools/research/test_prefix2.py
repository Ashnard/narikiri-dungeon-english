"""test_prefix2.py: how much of the leading byte sequence must be kept?

M3 showed that keeping the original 5-byte prefix 28 04 d9 07 01 and translating the rest is stable. This narrows the
prefix down, because 0x07 and 0x01 are the Japanese particle "'ga,'" - keeping them would leave Japanese inside the line.
The name control is 04 d9, so the natural target is: keep 28 (and the name), drop the particles, then write English.

Each candidate reports its encoded length against the 18-byte slot, plus the instability oracle.

    python -X utf8 tools/research/test_prefix2.py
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
SLOT = 18

CANDIDATES = {
    "P3 28 04 d9 + ' SAYS HELLO.'":  "{2804}{D920}SAYS HELLO.|",
    "P3b 28 04 d9 + ' CAME TO TALK.'": "{2804}{D920}CAME TO TALK.|",
    "P4 28 04 d9 07 + ' HELLO.'":    "{2804}{D907}20  HELLO.|",
    "P5 full prefix + ' HELLO.'":    "{2804}{D907}{01} HELLO.|",
}


def build_with(english, out_path):
    data = bh.ORIGINAL.read_bytes()
    rows = [r for r in insert.load_translations() if r[2] != ADDR]
    rows.append((f"override:{ADDR:#x}", 0, ADDR, None, english))
    buf, _ = insert.apply(data, rows)
    insert.fix_checksum(buf)
    Path(out_path).write_bytes(bytes(buf))


def main():
    for label, text in CANDIDATES.items():
        enc = insert.encode(text)
        if len(enc) > SLOT:
            print(f"{label}: SKIPPED, {len(enc)} bytes > slot {SLOT}")
            continue
        path = OUTDIR / f"p2_{abs(hash(label)) % 100000}.gbc"
        try:
            build_with(text, path)
        except Exception as exc:
            print(f"{label}: build failed - {exc}")
            continue
        r = br.test_build(path)
        print(f"{label}: enc={len(enc)}B worst_blank={r['worst_blank']:3d} "
              f"screens={len(r['hashes'])} {'STABLE' if not r['buggy'] else 'BUGGY'}")
        print(f"     bytes: {enc.hex()}")


if __name__ == "__main__":
    main()
