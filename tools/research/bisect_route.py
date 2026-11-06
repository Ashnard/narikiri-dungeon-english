"""bisect_route.py: find the translated bank responsible for the unstable room transition.

The repro is the user's route: three steps down, then right until the room changes, repeated with small timing jitter.
Measured on the full build, five attempts end on three different screens and one attempt shows a 90-frame blank; the
untouched dump ends on the same screen every time with only the normal 21-frame fade.

So the oracle is *instability*, not a specific picture: a build is "buggy" if any attempt blanks for >= PERSIST frames or
the attempts end on more than one distinct screen.

    python -X utf8 tools/research/bisect_route.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import blank_harness as bh  # noqa: E402
import nd  # noqa: E402
import route_test as rt  # noqa: E402

STATE = ROOT / "work" / "repro" / "after_intro.state"
OUTDIR = ROOT / "work" / "bisect"
PERSIST = 60


def test_build(rom, attempts=5, step_hold=18, step_settle=6, right_max=400):
    results = []
    for attempt in range(attempts):
        pb = nd.new_emulator(rom)
        with open(STATE, "rb") as fh:
            pb.load_state(fh)
        res = rt.run_attempt(pb, step_hold, step_settle, right_max, attempt * 2)
        pb.stop(save=False)
        results.append(res)
    hashes = {r["hash"] for r in results}
    worst_blank = max(r["blank_max"] for r in results)
    buggy = (worst_blank >= PERSIST) or (len(hashes) > 1)
    return {"hashes": sorted(hashes), "worst_blank": worst_blank, "buggy": buggy, "runs": results}


def main():
    import insert

    rows = insert.load_translations()
    banks = sorted({addr // 0x4000 for _n, _l, addr, _j, _e in rows})
    print(f"testing {len(banks)} banks; baseline translated build is buggy, vanilla is clean")

    baseline = test_build(ROOT / "build" / "topnd_en.gbc")
    print(f"BASELINE translated : worst_blank={baseline['worst_blank']:3d} "
          f"screens={len(baseline['hashes'])} buggy={baseline['buggy']}")
    vanilla = test_build(OUTDIR / "vanilla.gbc")
    print(f"BASELINE vanilla    : worst_blank={vanilla['worst_blank']:3d} "
          f"screens={len(vanilla['hashes'])} buggy={vanilla['buggy']}")

    clean = []
    for bank in banks:
        path = OUTDIR / f"nobank{bank:02d}.gbc"
        bh.build_variant(path, exclude_banks={bank})
        r = test_build(path)
        status = "BUGGY" if r["buggy"] else "clean"
        print(f"  bank {bank:2d} reverted: worst_blank={r['worst_blank']:3d} "
              f"screens={len(r['hashes'])} {status}")
        if not r["buggy"]:
            clean.append(bank)

    print()
    print("banks whose removal makes the route stable:", clean or "none")
    (OUTDIR / "bisect_results.json").write_text(json.dumps(clean), encoding="utf-8")


if __name__ == "__main__":
    main()
