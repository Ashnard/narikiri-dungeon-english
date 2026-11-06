"""find_phrases.py: locate strings containing given Japanese phrases, to catch text the extractor missed.

The extractor only covered the regions it knew about, so some in-game lines (chest/item messages) were never extracted
and never translated. This inverts the charmap, searches the ROM for the byte form of a phrase, then prints the whole
0x00-terminated string around each hit with its address and whether that address is already in the corpus.

    python -X utf8 tools/research/find_phrases.py たから はこ あけ てにいれ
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
SCRIPT = ROOT / "script"


def known_addresses():
    out = set()
    for path in SCRIPT.glob("bank*.txt"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            try:
                out.add(int(parts[0], 16))
            except (ValueError, IndexError):
                continue
    return out


def main():
    phrases = sys.argv[1:] or ["たから", "はこ", "あけ", "てにいれ"]
    rev = {}
    for code, ch in pc.CMAP.items():
        rev.setdefault(ch, code)

    data = ROM.read_bytes()
    known = known_addresses()
    seen = set()

    for phrase in phrases:
        try:
            pat = bytes(rev[ch] for ch in phrase)
        except KeyError as exc:
            print(f"{phrase!r}: character {exc} is not in the charmap")
            continue
        print(f"\n=== {phrase!r} -> {pat.hex()}")
        start = 0
        while True:
            idx = data.find(pat, start)
            if idx < 0:
                break
            start = idx + 1
            # expand to the enclosing 0x00-terminated run
            lo = data.rfind(b"\x00", max(0, idx - 200), idx)
            lo = lo + 1 if lo >= 0 else idx
            hi = data.find(b"\x00", idx)
            if hi < 0:
                continue
            if hi - lo > 200:
                continue
            key = (lo, hi)
            if key in seen:
                continue
            seen.add(key)
            raw = data[lo:hi]
            print(f"  {lo:#08X} bank {lo // 0x4000:2d} len {len(raw):3d} "
                  f"{'KNOWN' if lo in known else 'MISSING'}  {pc.decode(raw, 0)[:70]!r}")


if __name__ == "__main__":
    main()
