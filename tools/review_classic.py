"""review_classic.py: where can the classic-font dialogue say more (or read less cramped)?

The classic build's box is two lines of 16 glyphs, and the engine breaks after the 16th glyph, so a page holds 32
glyphs and a break may not land inside a word (check.py guards that). The corpus was authored against tight slots, so
this measures, per row: how many bytes the slot still has free, how full its pages are, and how the English length
compares with the Japanese. Rows with free bytes can be written out more naturally; rows at zero free bytes and well
under the Japanese length are the cramped ones.

    python -X utf8 tools/review_classic.py --out work/review/classic_capacity.xlsx
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, "tools")

import insert as ins  # noqa: E402
import page_check as pc  # noqa: E402

GLYPHS_PER_LINE = 16
PAGE_GLYPHS = 2 * GLYPHS_PER_LINE


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "work" / "review" / "classic_capacity.xlsx"))
    ap.add_argument("--tsv", default=str(ROOT / "work" / "review" / "classic_capacity.tsv"))
    args = ap.parse_args()

    dump = ins.ROM.read_bytes()
    jp = ins.extracted_japanese()

    rows = []
    for name, lineno, addr, _slot, en in ins.load_translations():
        end = dump.find(b"\x00", addr)
        slot = end - addr
        encoded = len(ins.encode(en))
        pages = en.split("|")
        used = sum(len(p) for p in pages)
        japanese = jp.get(addr, "")
        rows.append({
            "addr": addr,
            "line": lineno,
            "pages": len(pages),
            "slot": slot,
            "encoded": encoded,
            "free": slot - encoded,
            "glyphs": used,
            "capacity": PAGE_GLYPHS * len(pages),
            "fill": used / (PAGE_GLYPHS * len(pages)) if pages else 0,
            "jp_len": len(japanese),
            "ratio": used / len(japanese) if japanese else 0,
            "en": en,
            "jp": japanese,
        })

    room = [x for x in rows if x["free"] >= 10 and (x["ratio"] < 0.8 or x["fill"] < 0.7)]
    room.sort(key=lambda x: (-x["free"], x["ratio"]))
    cramped = [x for x in rows if x["free"] <= 1 and x["ratio"] < 0.55 and x["jp_len"] >= 20]
    cramped.sort(key=lambda x: (x["ratio"], -x["jp_len"]))
    short_pages = [x for x in rows if x["fill"] < 0.5]

    header = ["ADDR", "PAGES", "SLOT", "ENCODED", "FREE", "GLYPHS", "CAPACITY", "FILL", "JP_LEN", "RATIO",
              "ENGLISH", "JAPANESE"]

    def fmt(x):
        return [f"{x['addr']:06X}", str(x["pages"]), str(x["slot"]), str(x["encoded"]), str(x["free"]),
                str(x["glyphs"]), str(x["capacity"]), f"{x['fill']:.2f}", str(x["jp_len"]), f"{x['ratio']:.2f}",
                x["en"], x["jp"]]

    tsv = Path(args.tsv)
    tsv.parent.mkdir(parents=True, exist_ok=True)
    with tsv.open("w", encoding="utf-8") as f:
        f.write("\t".join(header) + "\n")
        for x in rows:
            f.write("\t".join(fmt(x)) + "\n")
    print(f"wrote {tsv} ({len(rows)} rows)")

    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = "summary"
    ws.append(["rows analysed", len(rows)])
    ws.append(["pages analysed", sum(x["pages"] for x in rows)])
    ws.append(["rows with 10 or more free bytes", len(room)])
    ws.append(["cramped rows (no free bytes, under 55% of the Japanese)", len(cramped)])
    ws.append(["pages under half full", len(short_pages)])
    ws.append([])
    ws.append(["classic layout", f"{GLYPHS_PER_LINE} glyphs a line, {PAGE_GLYPHS} a page"])

    def sheet(title, items):
        s = wb.create_sheet(title)
        s.append(header)
        for c in range(1, len(header) + 1):
            s.cell(row=1, column=c).font = Font(bold=True)
        for x in items:
            s.append(fmt(x))
        s.column_dimensions["K"].width = 78
        s.column_dimensions["L"].width = 50

    sheet("room_to_grow", room)
    sheet("cramped", cramped)
    sheet("short_pages", sorted(short_pages, key=lambda x: x["fill"]))
    wb.save(args.out)
    print(f"wrote {args.out}")
    print(f"free 10+: {len(room)}   cramped: {len(cramped)}   short pages: {len(short_pages)}")
    print()
    print("most free bytes:")
    for x in room[:8]:
        print(f"  {x['addr']:06X} free={x['free']:3d} fill={x['fill']:.2f} ratio={x['ratio']:.2f} :: {x['en'][:60]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
