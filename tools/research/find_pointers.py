"""find_pointers.py: locate 24-bit pointer tables so text can be expanded later.

The game stores pointers as 4-byte records `LO HI BANK 00`, and the pointer's low 16 bits are a 0x4000-window address
(0x4000-0x7FFF) whose top two bits come from the bank. `charmap_solved.is_pointer_record` uses exactly this shape to
keep pointer records out of the text extract; this tool finds them in bulk and reports each contiguous table.

Resolving a record:
    value  = LO | HI << 8 | BANK << 16
    target = BANK * 0x4000 + (value & 0x3FFF)

    python -X utf8 tools/research/find_pointers.py
    python -X utf8 tools/research/find_pointers.py --bank 71 --show
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import charmap_solved as cs  # noqa: E402
import nd  # noqa: E402


def resolve(record):
    value = record[0] | (record[1] << 8) | (record[2] << 16)
    return record[2] * 0x4000 + (value & 0x3FFF)


def scan(data, lo, hi):
    """Return {addr: record} for every pointer-shaped 4-byte record in range."""
    found = {}
    addr = lo
    while addr + 4 <= hi:
        record = data[addr:addr + 4]
        if cs.is_pointer_record(addr, bytes(record[:3])) and record[3] == 0x00:
            found[addr] = record
            addr += 4
        else:
            addr += 1
    return found


def tables(found):
    """Group adjacent records into tables."""
    out, run = [], []
    for addr in sorted(found):
        if run and addr != run[-1] + 4:
            out.append(run)
            run = []
        run.append(addr)
    if run:
        out.append(run)
    return [t for t in out if len(t) >= 4]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=int, default=None)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--min", type=int, default=4, help="minimum records to count as a table")
    ap.add_argument("--names", metavar="OUT", help="write every unique string the tables point at")
    args = ap.parse_args()

    data = nd.ROM.read_bytes()
    banks = [args.bank] if args.bank is not None else range(len(data) // 0x4000)
    grand = 0
    every_target = {}
    for bank in banks:
        lo = bank * 0x4000
        hi = min(lo + 0x4000, len(data))
        found = scan(data, lo, hi)
        if not found:
            continue
        tbls = [t for t in tables(found) if len(t) >= args.min]
        if not tbls:
            continue
        total = sum(len(t) for t in tbls)
        grand += total
        print(f"bank {bank:3d}: {len(tbls):3d} table(s), {total:5d} pointers "
              f"({len(found)} pointer-shaped records)")
        for t in tbls:
            first, last = t[0], t[-1]
            targets = [resolve(found[a]) for a in t]
            every_target.setdefault((bank, first, last), targets)
            head = [resolve(found[a]) for a in t[:3]]
            print(f"    {first:#07X}-{last:#07X}  {len(t):4d} records  "
                  f"-> {', '.join(f'{x:#07X}' for x in head)}"
                  + ("" if not args.show else f"  readable: "
                     f"{cs.decode(data, head[0], 12)!r}"))
    print(f"\ntotal pointers in tables >= {args.min} records: {grand}")

    if args.names:
        rows = []
        for (bank, first, last), targets in every_target.items():
            starts = sorted(set(targets))
            for i, start in enumerate(starts):
                end = data.find(b"\x00", start)
                if end < 0:
                    continue
                # A name is packed directly against the next one, so the safe slot is its own length: writing past it
                # would overwrite the following name. Repointing (see the table above) is the way to get more room.
                slot = end - start
                rows.append((start, slot, bank, first, cs.decode(data, start, slot + 4)))
        seen, uniq = set(), []
        for row in sorted(rows):
            if row[0] in seen:
                continue
            seen.add(row[0])
            uniq.append(row)
        out = Path(args.names)
        lines = ["# name strings reached through the pointer tables - extracted by tools/research/find_pointers.py",
                 "# addr\tslot\tbank39-table\tjapanese",
                 "# SLOT is the string's own length: these names are packed back to back, so English longer than SLOT",
                 "# needs a repoint through the table, not a longer write."]
        lines += [f"{a:06X}\t{s:3d}\t{bank:03d}:{first:06X}\t{t}" for a, s, bank, first, t in uniq]
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote {out}: {len(uniq)} unique name strings "
              f"({sum(1 for r in uniq if r[1] <= 5)} of them 5 bytes or shorter)")


if __name__ == "__main__":
    main()
