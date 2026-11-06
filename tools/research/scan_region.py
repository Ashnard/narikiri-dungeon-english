"""scan_region.py: list every string in a ROM range that has no translation.

The extract files turned out to be incomplete for some blocks (bank 2 around 0x09C5xx has translations whose addresses are
not in any extract), so list_missing.py cannot see the holes: it compares extracts with translations, and a string in
neither is invisible to it. This walks a byte range, decodes each 0x00-terminated run, and marks which addresses have a
translation - the unmarked ones are what still shows Japanese.

    python -X utf8 tools/research/scan_region.py 0x09C400 0x09C800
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

KANA = set()
for _code, _ch in pc.CMAP.items():
    if "\u3040" <= _ch <= "\u30ff" or "\u4e00" <= _ch <= "\u9fff":
        KANA.add(_ch)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("start", type=lambda s: int(s, 0))
    ap.add_argument("end", type=lambda s: int(s, 0))
    ap.add_argument("--min-len", type=int, default=3)
    args = ap.parse_args()

    data = ROM.read_bytes()
    translated = {row[2] for row in insert.load_translations()}

    pos = args.start
    while pos < args.end:
        nxt = data.find(b"\x00", pos)
        if nxt < 0:
            break
        run = data[pos:nxt]
        if len(run) >= args.min_len:
            text = pc.decode(run, 0)
            kana = sum(1 for c in text if c in KANA)
            if kana and kana / max(1, len(text)) >= 0.5:
                mark = "ok  " if pos in translated else "MISS"
                print(f"{mark} {pos:#08X} len {len(run):3d}  {text[:70]!r}")
        pos = nxt + 1


if __name__ == "__main__":
    main()
