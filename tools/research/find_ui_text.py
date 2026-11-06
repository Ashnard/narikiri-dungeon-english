"""find_ui_text.py: locate the menu/UI strings the player sees in Japanese, and say why each was missed.

The screenshots show untranslated UI text (status menu labels, the class-change tabs, the yes/no prompt, the save prompt,
and two Martel lines that should already be translated). For each phrase this finds every string that contains it, reports
the address, whether the BUILT rom still has Japanese there, and whether the address is in a text bank / text region - so
the cause is visible: missed bank, missed region, or a duplicate copy of a string we did translate.

    python -X utf8 tools/research/find_ui_text.py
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
BUILD = ROOT / "build" / "topnd_en.gbc"

PHRASES = ["とくぎ", "そうび", "どうぐ", "たいれつ", "さくせん", "つよさ", "ちゅうだん",
           "きがえ", "きる", "ぬぐ", "すかん", "なりきりし",
           "はい", "いいえ", "デ－タ", "マーテルのへや", "せかいじゅ", "あと", "フード", "ガルド"]


def main():
    dump = ROM.read_bytes()
    build = BUILD.read_bytes()
    rev = {}
    for code, ch in pc.CMAP.items():
        rev.setdefault(ch, code)

    for phrase in PHRASES:
        try:
            pat = bytes(rev[ch] for ch in phrase)
        except KeyError as exc:
            print(f"{phrase!r}: char {exc} not in charmap")
            continue
        rows = []
        start = 0
        while True:
            i = dump.find(pat, start)
            if i < 0:
                break
            start = i + 1
            lo = dump.rfind(b"\x00", max(0, i - 120), i) + 1
            hi = dump.find(b"\x00", i)
            if hi < 0:
                continue
            still_jp = dump[lo:hi] == build[lo:hi]
            rows.append((lo, lo // 0x4000, still_jp, pc.decode(dump[lo:hi], 0)))
        uniq = {}
        for lo, bank, still, text in rows:
            uniq.setdefault(lo, (bank, still, text))
        print(f"\n=== {phrase!r}: {len(uniq)} string(s)")
        for lo, (bank, still, text) in list(uniq.items())[:6]:
            mark = "JAPANESE" if still else "english"
            inbank = "text-bank" if bank in pc.TEXT_BANKS else "NOT-a-text-bank"
            inreg = "in-region" if pc.in_text_region(lo) else "OUTSIDE-region"
            print(f"  {lo:#08X} bank {bank:2d} {mark:9s} {inbank:16s} {inreg:15s} {text[:56]!r}")


if __name__ == "__main__":
    main()
