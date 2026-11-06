"""progress.py: how much of each text bank is translated.

    python -X utf8 tools/research/progress.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402
import nd  # noqa: E402
import roundtrip as rt  # noqa: E402


def main():
    data = nd.ROM.read_bytes()
    done = {row[2] for row in ins.load_translations()}
    print(f"{'bank':>5} {'total':>6} {'done':>5} {'left':>5}")
    total = left_total = 0
    for bank in cs.TEXT_BANKS:
        lo = bank * 0x4000
        hi = min(lo + 0x4000, len(data))
        rows = [a for a, pages in rt.strings_with_pages(data, lo, hi)
                if cs.in_text_region(a)
                and not cs.is_known_data(a)
                and not cs.is_pointer_record(a, b"\x02".join(pages))
                and not cs.pointer_prefix_length(data, a)
                and rt.looks_like_text(b"\x02".join(pages))
                and not (cs.needs_prose(a) and not cs.is_prose(b"\x02".join(pages)))]
        k = sum(1 for a in rows if a in done)
        print(f"{bank:5d} {len(rows):6d} {k:5d} {len(rows) - k:5d}")
        total += len(rows)
        left_total += len(rows) - k
    print(f"\ntotal {total} strings, {len(done)} translated, {left_total} left")


if __name__ == "__main__":
    main()
