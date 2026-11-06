"""bisect_inside.py: narrow the culprit to a single translation inside a bank.

Bank 40 was identified by reverting whole banks. Inside it, the test is the same instability oracle, driven by a binary
search over that bank's rows: build a ROM with half of them reverted, and if the route becomes stable the culprit is in
the reverted half (removing the cause is what stabilises it).

    python -X utf8 tools/research/bisect_inside.py --bank 40
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import bisect_route as br  # noqa: E402
import blank_harness as bh  # noqa: E402
import insert  # noqa: E402
import charmap_solved as pc  # noqa: E402

OUTDIR = ROOT / "work" / "bisect"


def build_without(addr_set, out_path):
    """Original dump + every translation except the addresses in addr_set."""
    data = bh.ORIGINAL.read_bytes()
    rows = [r for r in insert.load_translations() if r[2] not in addr_set]
    buf, _ = insert.apply(data, rows)
    insert.fix_checksum(buf)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes(buf))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=int, default=40)
    args = ap.parse_args()

    rows = [r for r in insert.load_translations() if r[2] // 0x4000 == args.bank]
    rows.sort(key=lambda r: r[2])
    print(f"bank {args.bank}: {len(rows)} translations")

    round_no = 0
    while len(rows) > 1:
        half = len(rows) // 2
        candidate = rows[:half]
        addrs = {r[2] for r in candidate}
        path = OUTDIR / f"bisect_r{round_no}.gbc"
        build_without(addrs, path)
        r = br.test_build(path)
        stable = not r["buggy"]
        print(f"round {round_no}: revert {len(candidate)} of {len(rows)} "
              f"(addr {candidate[0][2]:#07X}..{candidate[-1][2]:#07X}) -> worst_blank={r['worst_blank']:3d} "
              f"screens={len(r['hashes'])} {'STABLE' if stable else 'still buggy'}")
        rows = candidate if stable else rows[half:]
        round_no += 1

    culprit = rows[0]
    addr = culprit[2]
    raw, length = insert.string_at(bh.ORIGINAL.read_bytes(), addr)
    print()
    print(f"CULPRIT: {addr:#08X} (bank {addr // 0x4000}) slot {length} bytes")
    print(f"  Japanese: {pc.decode(raw, 0)!r}")
    print(f"  English : {culprit[4]!r}")
    (OUTDIR / "culprit.json").write_text(
        json.dumps({"addr": addr, "bank": addr // 0x4000, "jp": pc.decode(raw, 0), "en": culprit[4]}, indent=1),
        encoding="utf-8")


if __name__ == "__main__":
    main()
