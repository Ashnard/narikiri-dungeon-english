"""find_wrap.py: hunt for the dialogue line length (16) in the text engine.

The box is 20 tiles wide and text starts at column 2, so 18 columns are physically available but the engine wraps at
16. If that constant is a plain immediate in the text code, raising it is a small, low-risk way to buy 2 characters per
line without touching the renderer at all.

Searches bank 70 (which holds the dialogue draw path, e.g. 0x119753) for `CP 16`, `LD A,16`, `LD B,16` and `SUB 16`.

    python -X utf8 tools/research/find_wrap.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

ROM = nd.ROOT / "build" / "topnd_en.gbc"
BANK = 70
BASE = BANK * 0x4000

PATTERNS = {
    "CP 16   (FE 10)": bytes([0xFE, 0x10]),
    "LD A,16 (3E 10)": bytes([0x3E, 0x10]),
    "LD B,16 (06 10)": bytes([0x06, 0x10]),
    "LD C,16 (0E 10)": bytes([0x0E, 0x10]),
    "LD E,16 (1E 10)": bytes([0x1E, 0x10]),
    "SUB 16  (D6 10)": bytes([0xD6, 0x10]),
}


def main():
    data = ROM.read_bytes()
    lo, hi = BASE, BASE + 0x4000
    for name, pat in PATTERNS.items():
        hits, i = [], lo
        while True:
            i = data.find(pat, i, hi)
            if i < 0:
                break
            hits.append(i)
            i += 1
        print(f"{name}: {len(hits)} in bank {BANK}")
        for h in hits[:10]:
            print(f"   {h:06X}  ..{data[h - 10:h + 12].hex(' ')}..")
        print()


if __name__ == "__main__":
    main()
