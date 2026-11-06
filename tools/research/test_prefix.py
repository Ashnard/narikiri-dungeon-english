"""test_prefix.py: what exactly at 0x0A0000 is load-bearing?

The slot's original bytes are:
    28 04 d9 07 01 ca c5 bc b6 b9 c3 20 b7 cf bc c0 a1 02
which decodes as "(<name>が、はなしかけて きました。。" - i.e. it looks like ordinary dialogue starting with "(".

Before writing a real translation we need to know which bytes matter. Each variant below changes as little as possible:
  M1  one glyph in the MIDDLE changed, everything else byte-identical
  M2  only the FIRST byte changed (0x28 -> 0x29)
  M3  a full translation but keeping the original 5-byte prefix 28 04 d9 07 01

    python -X utf8 tools/research/test_prefix.py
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

ORIGINAL_TOKENS = ("{2804}{D907}{01CA}{C5BC}{B6B9}{C320}{B7CF}{BCC0}{A102}")

VARIANTS = {
    "M1 middle glyph 0xC3->0xC4": "{2804}{D907}{01CA}{C5BC}{B6B9}{C420}{B7CF}{BCC0}{A102}",
    "M2 first byte 28->29":       "{2904}{D907}{01CA}{C5BC}{B6B9}{C320}{B7CF}{BCC0}{A102}",
    "M3 keep prefix, translate":  "{2804}{D907}{01} SAYS HELLO.|",
}


def build_with(english, out_path):
    data = bh.ORIGINAL.read_bytes()
    rows = [r for r in insert.load_translations() if r[2] != ADDR]
    rows.append((f"override:{ADDR:#x}", 0, ADDR, None, english))
    buf, _ = insert.apply(data, rows)
    insert.fix_checksum(buf)
    Path(out_path).write_bytes(bytes(buf))


def main():
    data = bh.ORIGINAL.read_bytes()
    raw, length = insert.string_at(data, ADDR)
    print(f"original slot {length} bytes: {raw.hex()}")
    print(f"re-encoded from tokens:      {insert.encode(ORIGINAL_TOKENS).hex()}")
    assert insert.encode(ORIGINAL_TOKENS) == raw, "token form does not reproduce the original bytes"
    print("token form reproduces the original exactly\n")

    for label, text in VARIANTS.items():
        path = OUTDIR / f"prefix_{abs(hash(label)) % 10000}.gbc"
        try:
            build_with(text, path)
        except Exception as exc:                      # slot too small or bad token
            print(f"{label}: build failed - {exc}")
            continue
        r = br.test_build(path)
        print(f"{label}: enc={len(insert.encode(text))}B worst_blank={r['worst_blank']:3d} "
              f"screens={len(r['hashes'])} {'STABLE' if not r['buggy'] else 'BUGGY'}")


if __name__ == "__main__":
    main()
