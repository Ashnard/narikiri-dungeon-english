"""bisect_banks.py: which translated bank causes the blank-screen bug?

For each bank that carries translations, build a ROM with that bank's translations reverted to the Japanese original and
replay the recorded walk. If the screen stops going blank, the culprit is in that bank.

Starting from the post-intro savestate keeps each test to a few seconds, and the state was verified to load into a
modified build (a bank-2-reverted ROM still blanked at the same frame).

    python -X utf8 tools/research/bisect_banks.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import blank_harness as bh  # noqa: E402
import nd  # noqa: E402
import charmap_solved as pc  # noqa: E402

STATE = ROOT / "work" / "repro" / "after_intro.state"
OUTDIR = ROOT / "work" / "bisect"


def main():
    inputs = json.loads((ROOT / "work" / "repro" / "seed1_inputs.json").read_text(encoding="utf-8"))
    rows = __import__("insert").load_translations()
    banks = sorted({addr // 0x4000 for _n, _l, addr, _j, _e in rows})
    print(f"banks carrying translations: {banks}")
    print(f"{'bank':>5}  {'rows':>5}  result")

    results = {}
    for bank in banks:
        path = OUTDIR / f"nobank{bank:02d}.gbc"
        kept = bh.build_variant(path, exclude_banks={bank})
        pb = nd.new_emulator(path)
        with open(STATE, "rb") as fh:
            pb.load_state(fh)
        frame = bh.replay(pb, inputs)
        pb.stop(save=False)
        # rows kept = translations still present; a bank with N rows should leave total-N
        result = "BLANK" if frame is not None else "clean"
        results[bank] = result
        print(f"{bank:5d}  {kept:5d}  {result}" + (f" at {frame}" if frame else ""))

    clean = [b for b, r in results.items() if r == "clean"]
    print()
    if clean:
        print("candidate banks (reverting them stops the blank):", clean)
    else:
        print("no single bank removes the blank - the cause may span banks, or the state hides it")


if __name__ == "__main__":
    main()
