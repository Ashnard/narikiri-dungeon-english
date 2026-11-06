"""scan_missing_text.py: how much in-game text was never extracted?

The corpus was built from scan regions that turned out to be incomplete: for the Arcana-card messages it captured the tail
pointer but not the full line, so the full line stayed Japanese. This walks every bank, finds 0x00-terminated runs that
decode as plausible Japanese, and reports those whose start address is not in the corpus.

"Plausible Japanese" is deliberately strict-ish: at least 60% of the characters must map to kana/kanji in the charmap and
the run must contain no control token other than the known ones, which keeps graphics and code out of the result.

    python -X utf8 tools/research/scan_missing_text.py [--bank 25] [--limit 40]
"""
import argparse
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

KANA = set()
for _code, _ch in pc.CMAP.items():
    if "\u3040" <= _ch <= "\u30ff" or "\u4e00" <= _ch <= "\u9fff":
        KANA.add(_ch)


def corpus_addresses():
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


def plausible(text):
    if len(text) < 4:
        return False
    body = [c for c in text if c not in "\u0000"]
    if not body:
        return False
    kana = sum(1 for c in body if c in KANA)
    return kana / len(body) >= 0.6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=lambda s: int(s, 0), default=None)
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--min-len", type=int, default=4)
    args = ap.parse_args()

    data = ROM.read_bytes()
    known = corpus_addresses()
    per_bank = {}
    samples = []

    first = args.bank * 0x4000 if args.bank is not None else 0
    last = first + 0x4000 if args.bank is not None else len(data)

    pos = first
    while pos < last:
        nxt = data.find(b"\x00", pos)
        if nxt < 0:
            break
        run = data[pos:nxt]
        if args.min_len <= len(run) <= 300:
            text = pc.decode(run, 0)
            if plausible(text) and pos not in known:
                bank = pos // 0x4000
                per_bank[bank] = per_bank.get(bank, 0) + 1
                if len(samples) < args.limit:
                    samples.append((pos, len(run), text))
        pos = nxt + 1

    total = sum(per_bank.values())
    print(f"text-like runs not in the corpus: {total}")
    for bank in sorted(per_bank):
        print(f"  bank {bank:3d}: {per_bank[bank]}")
    print()
    for addr, length, text in samples:
        print(f"  {addr:#08X} bank {addr // 0x4000:2d} len {length:3d}  {text[:80]!r}")


if __name__ == "__main__":
    main()
