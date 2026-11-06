"""list_strings.py: print extracted strings with their byte slot and page structure, ready to translate.

The slot size is what a translation must fit; the page count is how many '|' the translation needs. Printing both
next to the Japanese means a batch can be translated without going back to the ROM for each line.

    python -X utf8 list_strings.py 0x0B400 0x0B800
    python -X utf8 list_strings.py 0x9C000 0x9C200 --min-len 20
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import charmap_solved as cs  # noqa: E402
import nd  # noqa: E402
from roundtrip import strings_with_pages  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo")
    ap.add_argument("hi")
    ap.add_argument("--min-len", type=int, default=2)
    ap.add_argument("--max-len", type=int, default=400)
    args = ap.parse_args()

    data = nd.ROM.read_bytes()
    lo, hi = int(args.lo, 16), int(args.hi, 16)
    for addr, pages in strings_with_pages(data, lo, hi):
        whole = b"\x02".join(pages)
        if not cs.looks_like_text(whole) if hasattr(cs, "looks_like_text") else False:
            continue
        raw = data[addr:data.find(b"\x00", addr)]
        if not (args.min_len <= len(raw) <= args.max_len):
            continue
        text = " | ".join(cs.decode(p, 0) for p in pages)
        print(f"{addr:06X}\tlen={len(raw):3d}\tpages={len(pages)}\t{text}")


if __name__ == "__main__":
    main()
