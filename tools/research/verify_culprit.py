"""verify_culprit.py: confirm the bisect result with an A/B test, not just the search path.

A binary search can converge on a false positive if the oracle is noisy, so this checks both directions:
  * reverting ONLY the suspect address must make the route stable;
  * reverting ONLY a neighbouring address in the same bank must leave it unstable.

    python -X utf8 tools/research/verify_culprit.py --suspect 0xA0000 --control 0xA0023
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import bisect_route as br  # noqa: E402
import bisect_inside as bi  # noqa: E402

OUTDIR = ROOT / "work" / "bisect"


def show(label, path, attempts=6):
    r = br.test_build(path, attempts=attempts)
    print(f"{label:28s} worst_blank={r['worst_blank']:3d} screens={len(r['hashes'])} "
          f"{'STABLE' if not r['buggy'] else 'BUGGY'}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suspect", type=lambda s: int(s, 0), default=0xA0000)
    ap.add_argument("--control", type=lambda s: int(s, 0), default=0xA0023)
    args = ap.parse_args()

    p1 = OUTDIR / "verify_suspect.gbc"
    bi.build_without({args.suspect}, p1)
    show(f"revert only {args.suspect:#07X}", p1)

    p2 = OUTDIR / "verify_control.gbc"
    bi.build_without({args.control}, p2)
    show(f"revert only {args.control:#07X}", p2)

    p3 = OUTDIR / "verify_both.gbc"
    bi.build_without({args.suspect, args.control}, p3)
    show("revert both", p3)


if __name__ == "__main__":
    main()
