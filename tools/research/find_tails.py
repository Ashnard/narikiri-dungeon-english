"""find_tails.py: locate the item-get tail strings ("<name>を てにいれました。").

The chest message is assembled from two parts: the item name (already translated) and a tail that is printed after it.
The tail is its own string in the ROM, starting with を, so the game can reuse one tail for every item. Those tails were
never extracted, which is why the name appears in English and the rest in Japanese.

This finds every string containing "てにいれました" and reports whether it starts at a 0x00 boundary (i.e. is itself a
string) and whether it has a translation.

    python -X utf8 tools/research/find_tails.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import insert  # noqa: E402
import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"


def main():
    data = ROM.read_bytes()
    translated = {row[2] for row in insert.load_translations()}
    # Japanese cannot go through insert.encode (that is the English encoder), so invert the charmap instead.
    rev = {}
    for code, ch in pc.CMAP.items():
        rev.setdefault(ch, code)
    pat = bytes(rev[ch] for ch in "てにいれました")
    print(f"searching for {pat.hex()} (てにいれました)")

    seen = set()
    start = 0
    while True:
        idx = data.find(pat, start)
        if idx < 0:
            break
        start = idx + 1
        lo = data.rfind(b"\x00", max(0, idx - 120), idx) + 1
        if lo in seen:
            continue
        seen.add(lo)
        hi = data.find(b"\x00", idx)
        raw = data[lo:hi]
        text = pc.decode(raw, 0)
        kind = "TAIL" if text.startswith("を") or text.startswith("、") else "full"
        print(f"  {lo:#08X} bank {lo // 0x4000:2d} len {len(raw):3d} {kind} "
              f"{'TRANSLATED' if lo in translated else 'missing'}  {text[:60]!r}")


if __name__ == "__main__":
    main()
