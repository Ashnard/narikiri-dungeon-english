"""bank_quality.py: how much of each candidate text bank is really text.

Prints, per bank: how many 0x00-terminated runs pass `charmap_solved.plausible_text`, and how many are excluded as
pointer records or as implausible. A bank that is mostly graphics data scores low here - bank 71 is the case that
exposed this (compressed art at the start, real item names at its tail).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import charmap_solved as cs  # noqa: E402
import nd  # noqa: E402


def main():
    data = nd.ROM.read_bytes()
    total_ok = total_ptr = total_bad = 0
    print(f"{'bank':>5} {'text':>6} {'ptr':>6} {'rejected':>9}")
    for bank in cs.TEXT_BANKS:
        lo = bank * 0x4000
        hi = min(lo + 0x4000, len(data))
        ok = ptr = bad = 0
        addr = lo
        while addr < hi:
            end = data.find(b"\x00", addr)
            if end < 0 or end > hi:
                break
            run = data[addr:end]
            if len(run) >= 2:
                if cs.is_pointer_record(addr, bytes(run)):
                    ptr += 1
                elif cs.plausible_text(run):
                    ok += 1
                else:
                    bad += 1
            addr = end + 1
        print(f"{bank:5d} {ok:6d} {ptr:6d} {bad:9d}")
        total_ok += ok
        total_ptr += ptr
        total_bad += bad
    print(f"\ntotal: {total_ok} text, {total_ptr} pointer records, {total_bad} rejected as implausible")


if __name__ == "__main__":
    main()
