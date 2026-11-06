"""bounds_gap.py: find text that sits OUTSIDE each bank's recorded TEXT_REGIONS.

Player screenshots kept turning up Japanese in places the pipeline could not see: bank 38 had a whole second text block
past 0x998D0, and bank 5 has real lines past 0x14A60 (0x14D53 = "ぼくらの、たのもしいなかま。いらうことを すなおにきくぞ!").
Every recorded region is a hand-derived bound, and each one was too tight somewhere.

This walks the whole ROM, decodes every 0x00-terminated run, and reports the ones that look like real dialogue - several
kana with Japanese punctuation - but fall outside every recorded region for their bank. Graphics rarely produces runs with
。 and 、 and no control codes, so this is a usable filter for finding the gaps.

    python -X utf8 tools/research/bounds_gap.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import charmap_solved as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
KANA = {ch for _c, ch in pc.CMAP.items() if "\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff"}


def looks_like_speech(text):
    if len(text) < 6:
        return False
    if "<" in text or "♥" in text:
        return False
    if "。" not in text and "、" not in text:
        return False
    kana = sum(1 for ch in text if ch in KANA)
    return kana / len(text) >= 0.85


def main():
    data = ROM.read_bytes()
    per_bank = {}
    samples = {}
    pos = 0
    while pos < len(data):
        nxt = data.find(b"\x00", pos)
        if nxt < 0:
            break
        run = data[pos:nxt]
        if 6 <= len(run) <= 260:
            text = pc.decode(run, 0)
            bank = pos // 0x4000
            if looks_like_speech(text) and bank in pc.TEXT_BANKS and not pc.in_text_region(pos):
                per_bank[bank] = per_bank.get(bank, 0) + 1
                samples.setdefault(bank, []).append((pos, text))
        pos = nxt + 1

    total = sum(per_bank.values())
    print(f"speech-like strings outside their bank's recorded region: {total}")
    for bank in sorted(per_bank):
        lo = min(a for a, _t in samples[bank])
        hi = max(a for a, _t in samples[bank])
        print(f"  bank {bank:2d}: {per_bank[bank]:3d} strings, {lo:#08X}..{hi:#08X}")
        for addr, text in samples[bank][:2]:
            print(f"      {addr:#08X} {text[:60]!r}")


if __name__ == "__main__":
    main()
