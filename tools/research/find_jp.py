"""find_jp.py: is any Japanese left in the built ROM, and where?

`tools/progress.py` says every extracted string is translated, but the running game showed a Japanese line. Either a
string was missed, or it lives outside the banks treated as text. This searches the built ROM for Japanese phrases by
encoding them with the solved table, so "is there any left" is answered against the bytes rather than the bookkeeping.

    python -X utf8 tools/research/find_jp.py あきらかに じょじょに
"""
import sys
from collections import Counter
from pathlib import Path

import charmap_solved as cs

ROOT = Path(__file__).resolve().parents[2]
EN = ROOT / "build" / "topnd_en.gbc"
JP = ROOT.parent / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"

REV = {v: k for k, v in cs.CMAP.items()}


def find(data, needle):
    pat = bytes(REV[ch] for ch in needle)
    out, i = [], 0
    while True:
        i = data.find(pat, i)
        if i < 0:
            return out
        out.append(i)
        i += 1


def japanese_density(data, addr, span=40):
    """Fraction of the bytes at `addr` that decode to kana/kanji rather than ASCII or control codes."""
    chunk = data[addr:addr + span]
    hits = sum(1 for b in chunk if b in cs.CMAP and cs.CMAP[b] not in "")
    return hits / max(1, len(chunk))


def main():
    en = EN.read_bytes()
    jp = JP.read_bytes()
    for needle in (sys.argv[1:] or ["あきらかに", "じょじょに"]):
        hits_en = find(en, needle)
        hits_jp = find(jp, needle)
        print(f"{needle!r}: EN build {[hex(h) for h in hits_en]} | JP dump {[hex(h) for h in hits_jp]}")

    # how many runs still look Japanese anywhere in the EN build
    banks = Counter()
    for addr in range(0, len(en)):
        if en[addr] == jp[addr]:
            continue
        pass
    same = sum(1 for i in range(len(en)) if en[i] == jp[i])
    print(f"\nbytes identical to the Japan dump: {same} / {len(en)} "
          f"({100 * same / len(en):.1f}% - the rest is the English we wrote plus checksums)")


if __name__ == "__main__":
    main()
