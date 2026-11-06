"""bounds_gap2.py: text outside recorded regions, correctly handling control codes.

The first version of this audit rejected any run containing "<", which excludes most real dialogue - lines with name or
item controls. That is why it reported only bank 5 while the screenshots kept showing more. This strips <XXXX> style
tokens first, then judges the remaining characters, and reports the block extent per bank so regions can be extended.

    python -X utf8 tools/research/bounds_gap2.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
KANA = {ch for _c, ch in pc.CMAP.items() if "\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff"}
TOKEN = re.compile(r"<[0-9A-F]{2,6}>")


def judge(text):
    body = TOKEN.sub("", text)
    if len(body) < 6:
        return None
    if "。" not in body and "、" not in body:
        return None
    kana = sum(1 for ch in body if ch in KANA)
    if kana / len(body) < 0.9:
        return None
    # graphics noise reuses a handful of kana over and over; real prose is varied
    if len(set(body)) < 8:
        return None
    return body


def main():
    data = ROM.read_bytes()
    per_bank = {}
    pos = 0
    while pos < len(data):
        nxt = data.find(b"\x00", pos)
        if nxt < 0:
            break
        run = data[pos:nxt]
        if 6 <= len(run) <= 400:
            bank = pos // 0x4000
            if bank in pc.TEXT_BANKS and not pc.in_text_region(pos):
                body = judge(pc.decode(run, 0))
                if body:
                    per_bank.setdefault(bank, []).append((pos, body))
        pos = nxt + 1

    total = sum(len(v) for v in per_bank.values())
    print(f"real-text candidates outside their bank's region: {total}")
    for bank in sorted(per_bank):
        items = per_bank[bank]
        lo = min(a for a, _b in items)
        hi = max(a for a, _b in items)
        print(f"\nbank {bank:2d}: {len(items)} string(s) between {lo:#08X} and {hi:#08X}")
        for addr, body in items[:6]:
            print(f"   {addr:#08X} {body[:56]!r}")


if __name__ == "__main__":
    main()
