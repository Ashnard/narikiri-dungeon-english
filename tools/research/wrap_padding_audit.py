"""wrap_padding_audit.py: every page that is readable but not canonically padded, with a trim candidate.

`tools/page_check.py` separates two things: a page that breaks **inside a word** (a real defect, guard 20) and a page
that is merely not **padded** to the canonical layout (readable, but the stored form differs from what the layout tool
would produce). The second class costs bytes to fix - canonical padding puts a space at every 16-glyph line end - and
their slots are full, so fixing them means trimming wording.

This exports them for review: what the box shows, what the canonical form would be, how many bytes short the slot is,
and a mechanical trim candidate that fits. The candidate is a *suggestion*; the wording is the translator's call.

    python -X utf8 tools/research/wrap_padding_audit.py --md docs/wrap-padding-audit.md \
        --xlsx work/wraps/wrap-padding-audit.xlsx
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert as ins  # noqa: E402
import page_check as pc  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
FILLERS = ("THE", "AND", "THAT", "A", "AN", "IS", "OF", "TO", "IT", "ALL", "BE")


def form_description_addresses():
    """Every address that the costume encyclopedia prints into its 32-cell field.

    Those strings are not dialogue: `tools/form_descriptions.py` pads them to 32 cells and the page wraps them itself.
    The 16-column rule - and therefore the padding class in this audit - does not apply to them, and treating them as
    dialogue pages is why a large share of the "unpadded" list exists at all.
    """
    import form_descriptions
    dump = ROM.read_bytes()
    return {off for _table_at, off in form_descriptions.entries(dump)}


def atoms(page):
    out, i = [], 0
    while i < len(page):
        m = pc.TOKEN.match(page, i)
        if m:
            out.append(m.group(0))
            i = m.end()
        else:
            out.append(page[i])
            i += 1
    return out


def drawn(page):
    """"What the box shows": the page with a break marker at every 16-glyph boundary."""
    a = atoms(page)
    parts = ["".join(a[i:i + pc.LINE]) for i in range(0, len(a), pc.LINE)]
    return " | ".join(p.rstrip() if i < len(parts) - 1 else p for i, p in enumerate(parts)) if parts else ""


def encoded(text):
    try:
        return len(ins.encode(text))
    except ins.InsertError:
        return None


def fits(page, pages, index, slot):
    """Would the row still fit the slot with `page` in place of `pages[index]`?"""
    candidate = list(pages)
    candidate[index] = page
    n = encoded("|".join(candidate))
    return n is not None and n <= slot


def is_canonical(page):
    return pc.wrap_page(page) == page and not pc.splits(page)


def trim_candidates(page):
    """Cheap, ordered wordings that lose as little as possible, each already canonical.

    Ordered by how much they cost the translation: punctuation first, then a leading filler word, and only then a
    content word. Most of these pages need more bytes than punctuation can free, so the honest answer for them is
    "reword it" - the table shows that rather than pretending a trim is free.
    """
    out = []
    body = page.strip()

    def add(text, what, severity):
        cand = pc.wrap_page(text)
        if cand != text:
            text, what = cand, what + " (re-padded)"
        if is_canonical(text):
            out.append((text, what, severity))

    add(body, "canonical padding only", "none")
    if body.endswith("..."):
        add(body[:-3] + ".", "drop two dots", "punctuation")
    if body.endswith("."):
        add(body[:-1], "drop the final period", "punctuation")
    words = body.split(" ")
    for filler in FILLERS:
        for i in range(len(words) - 1, -1, -1):
            if words[i] == filler:
                add(" ".join(words[:i] + words[i + 1:]), f"drop {filler!r}", "filler word")
                break
    if len(words) > 2:
        add(" ".join(words[:-1]), "drop the last word", "content word")
        add(" ".join(words[1:]), "drop the first word", "content word")
    return out


def collect():
    data = ROM.read_bytes()
    forms = form_description_addresses()
    rows = []
    for name, lineno, addr, _, en in ins.load_translations():
        slot = data.find(b"\x00", addr) - addr
        pages = en.split("|")
        for n, page in enumerate(pages, 1):
            if pc.splits(page):
                continue                    # a real defect, guard 20 owns it
            if pc.wrap_page(page) == page:
                continue                    # already canonical
            canonical = pc.wrap_page(page)
            need = encoded("|".join(pages[:n - 1] + [canonical] + pages[n:]))
            over = None if need is None else need - slot
            pick, what, severity = None, "", ""
            for cand, why, sev in trim_candidates(page):
                if fits(cand, pages, n - 1, slot):
                    pick, what, severity = cand, why, sev
                    break
            rows.append({
                "addr": addr, "page": n, "pages": len(pages), "slot": slot,
                "used": encoded(en), "over": over, "text": page, "drawn": drawn(page),
                "canonical": canonical, "trim": pick, "trim_kind": what, "severity": severity,
                "kind": "form description (32-cell field)" if addr in forms else "dialogue page",
            })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default=None)
    ap.add_argument("--xlsx", default=None)
    args = ap.parse_args()

    rows = collect()
    dialogue = [r for r in rows if r["kind"].startswith("dialogue")]
    forms = [r for r in rows if not r["kind"].startswith("dialogue")]
    print(f"{len(rows)} readable-but-unpadded page(s): {len(dialogue)} dialogue, {len(forms)} form description")
    print(f"{sum(1 for r in rows if r['trim'])} have a trim candidate that fits")

    if args.md:
        out = [
            "# Unpadded pages: audit for wording trims",
            "",
            "Generated by `tools/research/wrap_padding_audit.py`. These pages **draw correctly** - the 16-column break",
            "falls on a space - but they are not padded to the canonical layout, which costs bytes their slots do not",
            "have. `over` is how many bytes the row would exceed its slot by if padded as-is.",
            "",
            "* **dialogue pages** use the 16-column box, so the padding class applies to them.",
            f"* **form descriptions** ({len(forms)} of {len(rows)}) are printed by the costume encyclopedia into its own",
            "  **32-cell field** and padded by `tools/form_descriptions.py`. The 16-column rule does not apply; these are",
            "  listed only so nothing is hidden.",
            "",
            f"## Dialogue pages ({len(dialogue)})",
            "",
            "Sorted by what the cheapest trim would cost: punctuation < filler word < content word.",
            "",
            "| # | addr | page | slot | over | drawn in the box | trim cost | trim candidate | drops |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        order = {"punctuation": 0, "filler word": 1, "content word": 2, "none": 3, "": 4}
        dialogue.sort(key=lambda r: (order.get(r["severity"], 4), r["over"] if r["over"] is not None else 0))
        for i, r in enumerate(dialogue, 1):
            over = "-" if r["over"] is None else f"+{r['over']}"
            trim = f"`{r['trim']}`" if r["trim"] else "**needs rewording**"
            out.append(f"| {i} | `{r['addr']:06X}` | {r['page']}/{r['pages']} | {r['slot']} | {over} | "
                       f"`{r['drawn']}` | {r['severity'] or '-'} | {trim} | {r['trim_kind'] or '-'} |")
        out += ["", f"## Form descriptions - rule does not apply ({len(forms)})", "",
                "| # | addr | slot | drawn as the page prints it | trim candidate |",
                "|---|---|---|---|---|"]
        for i, r in enumerate(forms, 1):
            trim = f"`{r['trim']}`" if r["trim"] else "-"
            out.append(f"| {i} | `{r['addr']:06X}` | {r['slot']} | `{r['drawn']}` | {trim} |")
        Path(args.md).write_text("\n".join(out) + "\n", encoding="utf-8")
        print(f"wrote {args.md}")

    if args.xlsx:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "unpadded pages"
        headers = ["#", "kind", "trim cost", "addr", "page", "pages", "slot B", "used B", "over B",
                   "drawn in the box (| = 16-glyph break)", "current page text",
                   "canonical padding target", "trim candidate (fits)", "what the trim drops"]
        ws.append(headers)
        order = {"punctuation": 0, "filler word": 1, "content word": 2, "none": 3, "": 4}
        dialogue.sort(key=lambda r: (order.get(r["severity"], 4), r["over"] if r["over"] is not None else 0))
        for i, r in enumerate(dialogue + forms, 1):
            ws.append([i, r["kind"], r["severity"], f"{r['addr']:06X}", r["page"], r["pages"], r["slot"],
                       r["used"], r["over"], r["drawn"], r["text"], r["canonical"], r["trim"] or "",
                       r["trim_kind"]])
        head = Font(bold=True)
        fill = PatternFill("solid", fgColor="DDDDDD")
        for cell in ws[1]:
            cell.font = head
            cell.fill = fill
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        widths = [4, 30, 13, 8, 6, 6, 7, 7, 7, 46, 46, 46, 46, 26]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:N{ws.max_row}"

        notes = wb.create_sheet("method")
        for line in [
            "What this lists",
            "",
            "Pages that draw correctly but are not padded to the canonical layout. The engine breaks after the 16th",
            "glyph, so a line must end on a space to stay clean; these already do, so nothing looks wrong on screen.",
            "They simply differ from what tools/reflow.py would store, and padding them needs bytes the slots do not",
            "have - which is why a trim is needed to fix them.",
            "",
            "Two kinds",
            "  dialogue page           uses the 16-column box: the padding class applies.",
            "  form description        printed by the costume encyclopedia into its own 32-cell field and padded by",
            "                          tools/form_descriptions.py. The 16-column rule does NOT apply; listed for",
            "                          completeness only.",
            "",
            "Columns",
            "  over B          bytes the row would exceed its slot by if padded as-is",
            "  drawn in the box the page split at each 16-glyph break - exactly what the player sees",
            "  trim candidate  a mechanical wording change that fits the slot and stays canonical",
            "  drops           what that change removed; the wording itself is a translator's decision",
            "",
            "Regenerate with: python -X utf8 tools/research/wrap_padding_audit.py --md <md> --xlsx <xlsx>",
        ]:
            notes.append([line])
        notes.column_dimensions["A"].width = 110

        Path(args.xlsx).parent.mkdir(parents=True, exist_ok=True)
        wb.save(args.xlsx)
        print(f"wrote {args.xlsx}")


if __name__ == "__main__":
    main()

