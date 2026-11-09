"""review_capacity.py: where can a translation say more with the two-line page?

The VWF renderer gives a page two lines of 128 px (~30 characters each). Many rows were written for the old
one-line, 16-glyph box and still read tersely, so this measures, per row and per page, how much of that space is
actually used, how many bytes of the ROM slot are still free, and how the English compares with the Japanese.

    python -X utf8 tools/review_capacity.py --out work/review/capacity.xlsx
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import form_descriptions as fd  # noqa: E402
import insert as ins  # noqa: E402
import page_check as pc  # noqa: E402

PAGE_PX = 2 * pc.LINE_PX           # a page is two 128-px lines


def page_usage(page: str) -> tuple[int, int]:
    """(pixels used, lines) for one page."""
    _units, lines, _kinds = pc.layout(page)
    used = 0
    for line in lines:
        width = 0
        for idx in line:
            width += pc.units(page)[idx][1]
        used += width
    return used, len(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "work" / "review" / "capacity.xlsx"))
    ap.add_argument("--tsv", default=str(ROOT / "work" / "review" / "capacity.tsv"))
    args = ap.parse_args()

    dump = ins.ROM.read_bytes()
    desc = {off for _, off in fd.entries(dump)}
    jp = ins.extracted_japanese()

    rows = []
    for r in ins.load_translations():
        addr = r[2]
        if addr in desc:
            continue
        end = dump.find(b"\x00", addr)
        slot = end - addr
        en = r[4]
        pages = en.split("|")
        used = 0
        lines_total = 0
        for page in pages:
            u, n = page_usage(page)
            used += u
            lines_total += n
        capacity = PAGE_PX * len(pages)
        free_bytes = slot - len(ins.encode(en))
        room_px = capacity - used
        japanese = jp.get(addr, "")
        rows.append({
            "addr": addr,
            "pages": len(pages),
            "slot": slot,
            "free_bytes": free_bytes,
            "used_px": used,
            "room_px": room_px,
            "fill": used / capacity if capacity else 0,
            "lines": lines_total,
            "chars": len(en.replace("|", "")),
            "jp_len": len(japanese),
            "ratio": len(en.replace("|", "")) / len(japanese) if japanese else 0,
            "en": en,
            "jp": japanese,
        })

    # Candidates: pages that read terse and have room. A page is "terse" when it uses under half of its two lines,
    # or when it is a single line of fewer than ~40 px of text (a word or two alone on screen).
    short = [x for x in rows if x["fill"] < 0.5 and x["free_bytes"] >= 8]
    short.sort(key=lambda x: (x["fill"], -x["free_bytes"]))
    one_line = [x for x in rows if x["lines"] <= x["pages"] and x["fill"] < 0.45 and x["free_bytes"] >= 12]
    tiny_pages = [x for x in rows if x["chars"] <= 3 * x["pages"]]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tsv = Path(args.tsv)

    columns = ["addr", "pages", "used_px", "room_px", "fill", "free_bytes", "chars", "jp_len", "ratio", "en", "jp"]
    header = ["ADDR", "PAGES", "USED_PX", "ROOM_PX", "FILL", "FREE_BYTES", "CHARS", "JP_LEN", "RATIO", "ENGLISH", "JAPANESE"]

    def fmt(x):
        row = []
        for c in columns:
            v = x[c]
            if c == "addr":
                row.append(f"{v:06X}")
            elif c == "fill":
                row.append(f"{v:.2f}")
            elif c == "ratio":
                row.append(f"{v:.2f}")
            else:
                row.append(str(v))
        return row

    with tsv.open("w", encoding="utf-8") as f:
        f.write("\t".join(header) + "\n")
        for x in rows:
            f.write("\t".join(fmt(x)) + "\n")
    print(f"wrote {tsv} ({len(rows)} rows)")

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font

        wb = Workbook()
        ws = wb.active
        ws.title = "summary"
        ws.append(["rows analysed", len(rows)])
        ws.append(["pages analysed", sum(x["pages"] for x in rows)])
        ws.append(["pages under 50% full", len(short)])
        ws.append(["pages that use one line only", len(one_line)])
        ws.append(["rows of 3 characters per page or fewer", len(tiny_pages)])
        ws.append([])
        ws.append(["Candidate rows: under 50% of the two-line page used and at least 8 free bytes"])
        for row in (short, one_line, tiny_pages):
            ws.append([f"  {len(row)} rows"])

        sheet = wb.create_sheet("candidates")
        sheet.append(header)
        for c in range(1, len(header) + 1):
            sheet.cell(row=1, column=c).font = Font(bold=True)
        for x in sorted(rows, key=lambda y: (y["fill"], -y["free_bytes"])):
            sheet.append(fmt(x))
        sheet.column_dimensions["J"].width = 80
        sheet.column_dimensions["K"].width = 60

        # Rows whose Japanese is much longer than the English and whose slot still has room: these are the ones that
        # read terse or clipped, and they are the best place to spend the second line.
        awkward = [x for x in rows if x["jp_len"] >= 20 and x["ratio"] < 0.5 and x["free_bytes"] >= 8]
        awkward.sort(key=lambda y: (y["ratio"], -y["jp_len"]))
        sheet2 = wb.create_sheet("awkward")
        sheet2.append(header)
        for c in range(1, len(header) + 1):
            sheet2.cell(row=1, column=c).font = Font(bold=True)
        for x in awkward:
            sheet2.append(fmt(x))
        sheet2.column_dimensions["J"].width = 80
        sheet2.column_dimensions["K"].width = 60

        sheet3 = wb.create_sheet("one_line")
        sheet3.append(header)
        for c in range(1, len(header) + 1):
            sheet3.cell(row=1, column=c).font = Font(bold=True)
        for x in sorted(one_line, key=lambda y: (y["fill"], -y["free_bytes"])):
            sheet3.append(fmt(x))
        sheet3.column_dimensions["J"].width = 80
        sheet3.column_dimensions["K"].width = 60

        # Room to grow: how many characters a row could still take, from the space left on its pages and from the
        # bytes left in its slot. Filtered to rows whose Japanese is longer than the English, i.e. where there is
        # something more to say.
        grow_header = header + ["ADD_CHARS"]
        grow = []
        for x in rows:
            add = min(x["free_bytes"], int(x["room_px"] // 4))
            if add >= 12 and x["ratio"] < 0.8 and x["jp_len"] >= 12:
                grow.append((add, x))
        grow.sort(key=lambda t: (-t[0], t[1]["ratio"]))
        sheet4 = wb.create_sheet("room_to_grow")
        sheet4.append(grow_header)
        for c in range(1, len(grow_header) + 1):
            sheet4.cell(row=1, column=c).font = Font(bold=True)
        for add, x in grow:
            sheet4.append(fmt(x) + [str(add)])
        sheet4.column_dimensions["J"].width = 80
        sheet4.column_dimensions["K"].width = 60

        ws.append(["awkward (Japanese long, English short, room left)", len(awkward)])
        ws.append(["rows that can take 12 or more extra characters", len(grow)])
        wb.save(out)
        print(f"wrote {out}")
        print(f"awkward rows: {len(awkward)}")
        print(f"rows with room to grow: {len(grow)}")
    except Exception as e:  # openpyxl is optional for the TSV path
        print(f"xlsx skipped: {e}")

    print()
    print(f"rows: {len(rows)}   pages: {sum(x['pages'] for x in rows)}")
    print(f"pages under 50% full: {len(short)}")
    print(f"pages that use only one line at all: {len(one_line)}")
    print(f"rows of 3 chars per page or fewer: {len(tiny_pages)}")
    print()
    print("tightest 12:")
    for x in short[:12]:
        print(f"  {x['addr']:06X} pages={x['pages']} fill={x['fill']:.2f} free={x['free_bytes']:3d} :: {x['en'][:64]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
