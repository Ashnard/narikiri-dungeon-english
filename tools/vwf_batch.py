"""vwf_batch.py: export translated rows for the creative pass at the VWF's line width.

Unlike `tl_batch.py` (which exports *untranslated* strings), this exports rows that already have an English line, with
the Japanese next to it, so a translator can re-express the same meaning using the ~30-character line the variable-width
font gave us instead of the old 16-glyph grid.

Output `work/tl/vwf<tag>.tsv`, tab-separated, header row:

    ADDR    SLOT    PAGES    JAPANESE    CURRENT

- `SLOT` is the hard byte budget the new English must fit (the ROM string's own length, `|` = one byte).
- `PAGES` is the Japanese page count; the new English must have exactly `PAGES - 1` pipe characters.
- `JAPANESE` keeps its `<04DB>`-style control tokens; the English must carry the same token as `{04DB}`.
- `CURRENT` is the English in the build now - revise it, do not retranslate from scratch unless it is wrong.

The new English is written as flowing words with single spaces and `|` for a page break; `tools/merge_vwf_batch.py`
lays it out for the 128 px line (placing the `{01}` line breaks itself). Do not write `{01}` by hand.

    python -X utf8 tools/vwf_batch.py --bank 40 --limit 40
    python -X utf8 tools/vwf_batch.py --addr 0x0A1B0B
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import form_descriptions as fd  # noqa: E402
import insert as ins            # noqa: E402

TL = ROOT / "work" / "tl"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=int, default=None)
    ap.add_argument("--addr", default=None,
                    help="one address or a comma-separated list, e.g. 0x0A1B0B,0x07BBD5")
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--skip", type=int, default=0)
    ap.add_argument("--min-chars", type=int, default=0, help="skip rows whose English is shorter than this")
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()
    if args.bank is None and args.addr is None:
        raise SystemExit("give --bank N or --addr 0xADDR[,0xADDR...]")
    wanted: set[int] | None = None
    if args.addr is not None:
        wanted = {int(part, 0) for part in args.addr.replace(" ", "").split(",") if part}

    dump = ins.ROM.read_bytes()
    jp = ins.extracted_japanese()
    descriptions = {off for _table_at, off in fd.entries(dump)}
    rows = [row for row in ins.load_translations() if row[2] not in descriptions]
    if args.bank is not None:
        lo, hi = args.bank * 0x4000, (args.bank + 1) * 0x4000
        rows = [row for row in rows if lo <= row[2] < hi]
    if wanted is not None:
        rows = [row for row in rows if row[2] in wanted]
    rows.sort(key=lambda row: row[2])

    picked = []
    for row in rows:
        addr, en = row[2], row[4]
        if len(en) < args.min_chars:
            continue
        end = dump.find(b"\x00", addr)
        if end < 0:
            continue
        japanese = jp.get(addr)
        if not japanese:
            continue
        pages = dump[addr:end].count(0x02) + 1
        picked.append((addr, end - addr, pages, japanese, en))
    if args.skip:
        picked = picked[args.skip:]
    if args.limit:
        picked = picked[:args.limit]
    if not picked:
        raise SystemExit("nothing to export")

    TL.mkdir(parents=True, exist_ok=True)
    if args.bank is not None:
        tag = f"bank{args.bank:03d}"
    elif wanted and len(wanted) == 1:
        tag = f"addr{next(iter(wanted)):06X}"
    else:
        tag = "addrs"
    path = TL / f"vwf{args.tag or tag}.tsv"
    lines = ["\t".join(["ADDR", "SLOT", "PAGES", "JAPANESE", "CURRENT"])]
    for addr, slot, pages, japanese, en in picked:
        lines.append("\t".join([f"{addr:06X}", str(slot), str(pages), japanese, en]))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}: {len(picked)} rows, "
          f"{sum(r[1] for r in picked)} bytes of slot, {sum(r[2] for r in picked)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
