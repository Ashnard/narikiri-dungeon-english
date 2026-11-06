"""find_pattern.py: where in the ROM does the prologue's on-screen byte sequence live?

The textbox showed "・・・子供には、おおきな かわのうせいが あります。".  Find its byte pattern
using the proven byte->char map, without assuming which bank or which whitespace codes it uses.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
data = (ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc").read_bytes()

BASE = 0x5398
MAP = 0xC8
CHAR = {}
for i in range(MAP):
    lead = data[BASE + i] << 8
    kana = data[BASE + 0x64 + i]
    if kana != 0xFF:
        try:
            CHAR[i] = (lead | kana).to_bytes(2, "big").decode("shift_jis")
        except UnicodeDecodeError:
            pass
for table in (0x5325, 0x6A64):
    for k in range(26):
        b = data[table + k]
        if b and b not in CHAR:
            try:
                CHAR[b] = (0x82C5 + k).to_bytes(2, "big").decode("shift_jis")
            except UnicodeDecodeError:
                pass
CHAR[0x0D] = "\n"
CHAR[0x01] = "$"

BYTEOF = {}
for b, ch in CHAR.items():
    BYTEOF.setdefault(ch, b)

print("map size", len(CHAR), "unique chars", len(BYTEOF))


def render(off, limit=96):
    out = []
    for i in range(limit):
        if off + i >= len(data):
            break
        c = data[off + i]
        out.append(CHAR.get(c, f"<{c:02X}>"))
    return "".join(out)


def find(seq_chars):
    pat = [BYTEOF[c] for c in seq_chars if c in BYTEOF]
    if len(pat) < 3:
        return []
    hits = []
    start = 0
    pat_b = bytes(pat)
    while True:
        o = data.find(pat_b, start)
        if o < 0:
            break
        hits.append(o)
        start = o + 1
    return hits


for label, chars in [("子供には", "子供には"), ("おおきな", "おおきな"), ("かわのうせい", "かわのうせい"),
                     ("せいが", "せいが"), ("あります", "あります")]:
    hits = find(chars)
    print(f"{label}: {len(hits)} hits", [hex(h) for h in hits[:12]])
    for h in hits[:6]:
        print(f"    @{h:#08X}: {render(max(0, h - 48), 120)!r}")
