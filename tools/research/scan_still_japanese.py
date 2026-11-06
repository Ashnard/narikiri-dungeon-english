"""scan_still_japanese.py: list strings that the build left in Japanese.

Rather than hunting for the address of one message, scan the BUILT ROM for text that is still Japanese. Any run that
decodes to kana-heavy text and is byte-identical to the dump has not been translated - that is the real work list, and it
includes whatever the chest message uses.

    python -X utf8 tools/research/scan_still_japanese.py --min-kana 0.6 --limit 60
    python -X utf8 tools/research/scan_still_japanese.py --contains てにいれました
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import charmap_solved as pc  # noqa: E402

DUMP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

KANA = {ch for _c, ch in pc.CMAP.items()
        if "\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff"}


def runs(data, min_len, max_len):
    """Yield (addr, raw) for every 0x00-terminated run in range."""
    pos = 0
    size = len(data)
    while pos < size:
        nxt = data.find(b"\x00", pos)
        if nxt < 0:
            return
        raw = data[pos:nxt]
        if min_len <= len(raw) <= max_len:
            yield pos, raw
        pos = nxt + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-kana", type=float, default=0.6)
    ap.add_argument("--min-len", type=int, default=4)
    ap.add_argument("--max-len", type=int, default=200)
    ap.add_argument("--contains", default=None, help="only report strings whose decoded text contains this")
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--skip-identical-region", action="store_true",
                    help="ignore runs that are byte-identical in dump and build (the normal case)")
    args = ap.parse_args()

    dump = DUMP.read_bytes()
    build = BUILD.read_bytes()

    found = 0
    for addr, raw in runs(build, args.min_len, args.max_len):
        text = pc.decode(raw, 0)
        kana = sum(1 for ch in text if ch in KANA)
        if not text or kana / len(text) < args.min_kana:
            continue
        if args.contains and args.contains not in text:
            continue
        # unchanged from the dump means untranslated
        if build[addr:addr + len(raw)] != dump[addr:addr + len(raw)]:
            continue
        found += 1
        if found <= args.limit:
            print(f"{addr:#08X} bank {addr // 0x4000:2d} len {len(raw):3d}  {text[:76]!r}")

    print(f"\ntotal still-Japanese runs: {found}")


if __name__ == "__main__":
    main()
