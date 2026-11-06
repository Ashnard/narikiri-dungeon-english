"""tl_batch.py: export a bank's untranslated strings as a translation batch for a translator agent.

Writes `work/tl/<batch>.tsv` with one line per string:

    ADDR <TAB> SLOT <TAB> PAGES <TAB> JAPANESE

`SLOT` is the byte budget the English must fit (including any `{XXYY}` control bytes), and `PAGES` is how many `|`
page breaks the translation needs. Both are read off the ROM, so a translator never has to guess.

Already-translated addresses are skipped, so re-exporting after a merge only hands out new work.

    python -X utf8 tools/tl_batch.py --bank 39
    python -X utf8 tools/tl_batch.py --bank 71 --limit 60
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402
from roundtrip import strings_with_pages, looks_like_text  # noqa: E402

TL = ROOT / "work" / "tl"


def translated_addresses():
    return {row[2] for row in ins.load_translations()}


def batch_rows(data, bank, limit):
    lo = bank * 0x4000
    hi = min(lo + 0x4000, len(data))
    done = translated_addresses()
    rows = []
    for addr, pages in strings_with_pages(data, lo, hi):
        whole = b"\x02".join(pages)
        if cs.is_pointer_record(addr, whole):
            continue          # a 24-bit pointer record, not a string
        if cs.is_known_data(addr):
            continue          # an agent proved this address is a table, not text
        if not cs.in_text_region(addr):
            continue          # past the dialogue: script tables and opcode streams (bank 39's tail)
        shift = cs.pointer_prefix_length(data, addr)
        if shift:
            # a 16-bit address table glued to the front of the string; the string starts after it
            addr += shift
            whole = whole[shift:]
            # The exclusion list has to be re-checked on the SHIFTED address: 0x00C426 and 0x00C5E0 are produced by a
            # shift, so testing only the run's original start let both back into every new batch.
            if cs.is_known_data(addr) or not cs.in_text_region(addr):
                continue
            if addr in done:
                continue
        if not looks_like_text(whole):
            continue
        if addr in done:
            continue
        raw = data[addr:data.find(b"\x00", addr)]
        if len(raw) < 3:
            continue
        text = " | ".join(cs.decode(p, 0) for p in pages)
        rows.append((addr, len(raw), len(pages), text))
        if limit and len(rows) >= limit:
            break
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=int, required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--tag", default=None)
    # Already-translated rows are skipped automatically, but rows that are merely ALREADY BATCHED are not, so asking for
    # a second batch from the same bank returned the first batch again. --skip pages past rows already handed out.
    ap.add_argument("--skip", type=int, default=0, help="rows to skip (for a second batch from the same bank)")
    args = ap.parse_args()

    data = ins.ROM.read_bytes()
    rows = batch_rows(data, args.bank, args.limit if not args.skip else args.skip + args.limit)
    if args.skip:
        rows = rows[args.skip:]
    if not rows:
        print(f"bank {args.bank}: nothing left to translate")
        return
    TL.mkdir(parents=True, exist_ok=True)
    path = TL / (args.tag + ".tsv" if args.tag else f"bank{args.bank:03d}.tsv")
    lines = ["\t".join(["ADDR", "SLOT", "PAGES", "JAPANESE"])]
    for addr, slot, pages, text in rows:
        lines.append(f"{addr:06X}\t{slot}\t{pages}\t{text}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}: {len(rows)} strings, "
          f"{sum(r[1] for r in rows)} bytes of Japanese")


if __name__ == "__main__":
    main()
