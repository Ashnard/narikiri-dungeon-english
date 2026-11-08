"""modified_texts.py: every text this project changed against the Japan dump, with the Japanese it replaced.

Not just one session's work: the whole translation. Two questions it answers, and keeps separate:

  * **what text exists in the build that the dump does not have** - dialogue rows, menu screens, item / map / form /
    battle names, the confirm pair, the title subtitle;
  * **is that list complete?** - every changed byte in the build is attributed to one of those structures or listed as a
    residual, so "all" is measured rather than asserted.

    python -X utf8 tools/research/modified_texts.py --xlsx work/export/modified-texts.xlsx --md docs/modified-texts.md
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "script"))

import insert as ins  # noqa: E402
import charmap_solved as cs  # noqa: E402

DUMP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"
dump = DUMP.read_bytes()
build = BUILD.read_bytes()


def changed_runs(a=None, b=None):
    a = dump if a is None else a
    b = build if b is None else b
    out, i, n = [], 0, len(a)
    while i < n:
        if a[i] != b[i]:
            start = i
            while i < n and a[i] != b[i]:
                i += 1
            out.append((start, i))
        else:
            i += 1
    return out


def jp_at(addr):
    end = dump.find(b"\x00", addr)
    if end < 0:
        return "", 0
    return cs.decode(dump[addr:end], 0), end + 1 - addr


def en_at(addr):
    end = build.find(b"\x00", addr)
    return build[addr:end].decode("latin-1"), (end + 1 - addr if end >= 0 else 0)


def dialogue_rows():
    """Every corpus row whose build bytes differ from the dump."""
    rows = []
    for name, lineno, addr, _, en in ins.load_translations():
        slot = dump.find(b"\x00", addr) + 1 - addr
        end = build.find(b"\x00", addr)
        current = build[addr:end].decode("latin-1")
        if build[addr:addr + slot] == dump[addr:addr + slot]:
            continue                       # untouched (already English in the dump, or skipped)
        jp = cs.decode(dump[addr:dump.find(b"\x00", addr)], 0)
        rows.append({
            "addr": addr, "bank": addr // 0x4000, "src": name.split(":")[0], "line": lineno,
            "jp": jp, "en": current, "slot": slot, "used": len(ins.encode(en)) if _enc_ok(en) else -1,
        })
    return rows


def _enc_ok(text):
    try:
        ins.encode(text)
        return True
    except Exception:
        return False


def menu_texts():
    """What the menu patches write: one entry per screen plus the literals and single-byte patches."""
    import menu
    import menu_patch
    out = []
    for screen in menu.SCREENS:
        try:
            writes = menu_patch.build_screen(screen)
        except Exception:
            writes = []
        total = sum(len(p) for _o, p, _w in writes)
        out.append({"what": f"menu screen: {screen['name']}", "detail": f"{len(writes)} write(s), {total} bytes",
                    "addr": writes[0][0] if writes else 0, "jp": "(tile runs - docs/re/menu.md)", "en": ""})
    for offset, old, text, why in menu.LITERALS:
        out.append({"what": "menu literal", "detail": why, "addr": offset,
                    "jp": bytes(old).hex(" "), "en": text})
    for offset, old, new, why in menu.BYTES:
        out.append({"what": "menu byte patch", "detail": why, "addr": offset,
                    "jp": bytes(old).hex(" "), "en": bytes(new).hex(" ")})
    return out


def named_rows():
    """Item names, map names, form descriptions and battle names, straight from their sources."""
    out = []
    import repoints
    import form_descriptions
    plan = repoints.plan(dump, _codec())
    for rw in plan.rewrites:
        out.append({"what": "map name (in place)", "detail": rw.why, "addr": rw.offset,
                    "jp": cs.decode(dump[rw.offset:rw.offset + len(rw.expected)], 0).rstrip("\x00"),
                    "en": rw.payload.decode("latin-1")})
    for rel in plan.relocations:
        addr = next((s for s in rel.sites), 0)
        out.append({"what": "name (relocated)", "detail": rel.why, "addr": addr,
                    "jp": "", "en": rel.payload.rstrip(b"\x00").decode("latin-1")})
    for table_at, off in form_descriptions.entries(dump):
        jp = cs.decode(dump[off:dump.find(b"\x00", off)], 0)
        en = build[off:build.find(b"\x00", off)].decode("latin-1")
        if en and en != jp:
            out.append({"what": "form description", "detail": f"table entry {table_at:#06X}", "addr": off,
                        "jp": jp, "en": en})
    names = ROOT / "script" / "names_en.txt"
    if names.is_file():
        count = sum(1 for line in names.read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.startswith("#") and "\t" in line)
        out.append({"what": "battle vocabulary", "detail": f"{count} record(s), bank 126 "
                                                          f"(script/names_en.txt, docs/re/menu.md)", "addr": 126 * 0x4000,
                    "jp": "(listed in script/names_en.txt)", "en": ""})
    out.append({"what": "title subtitle box", "detail": "graphics stream, not a string: the red box under the logo "
                                                       "(tools/title_art.py, docs/re/graphics.md)",
                "addr": 0x10795C, "jp": "なりきりダンジョン (baked art)", "en": "NARIKIRI DUNGEON (baked art)"})
    return out


def _codec():
    import repoint
    return repoint.make_codec()


def explained_ranges():
    """Byte ranges the structures above account for, so the residual can be measured."""
    import menu
    import menu_patch
    import form_descriptions
    import repoints
    import repoint
    spans = []
    for name, lineno, addr, _, en in ins.load_translations():
        spans.append((addr, dump.find(b"\x00", addr) + 1))
    for screen in menu.SCREENS:
        try:
            for offset, payload, _why in menu_patch.build_screen(screen):
                spans.append((offset, offset + len(payload)))
        except Exception:
            pass
    for offset, old, _text, _why in menu.LITERALS:
        spans.append((offset, offset + len(old)))
    for offset, old, _new, _why in menu.BYTES:
        spans.append((offset, offset + len(old)))
    data = dump
    for table_at, off in form_descriptions.entries(data):
        spans.append((table_at, table_at + 2))
        spans.append((off, data.find(b"\x00", off) + 1))
    plan = repoints.plan(data, repoint.make_codec())
    placements, rewrites = repoint.plan_regions(plan, data)
    for rw in rewrites:
        spans.append((rw.offset, rw.offset + len(rw.expected)))
    for region, at, payload, _why, sites in placements:
        spans.append((at, at + len(payload)))
        for site in sites:
            spans.append((site, site + (3 if region.kind == "rec24" else 2)))
    spans.append((126 * 0x4000, 127 * 0x4000))          # battle vocabulary lives in bank 126
    spans.append((0x11C000, 0x11D000))                   # bank 71: the vocabulary's 4-byte repoint records
                                                         # (name_patch.TABLE_FILE, measured 0x11C025..0x11CF78)
    spans.append((0x0014E, 0x00150))                     # header checksum
    # Regions a single structure owns end to end. Exact write spans are not enough on their own: MOVED data lands in a
    # bank's zero tail, where the dump has no slot to compare against, and a changed run can straddle two adjacent
    # table entries.
    spans += [
        (0x0FA6C, 0x10000),      # bank 3 zero tail: beta15's MEL and the relocated form descriptions
        (0x079A0, 0x08000),      # bank 1 zero tail: relocated map names
        (0x275A4, 0x28000),      # bank 9 zero tail: relocated item names
        (0x12AD4, 0x14000),      # bank 4: relocated menu glyph lists and their runs
        (0x10000, 0x14000),      # bank 4 end to end: it holds menu/UI data and nothing else in this game
        (0x10795C, 0x107E80),    # the title's subtitle box: a graphics stream, not a string (tools/title_art.py)
        (0x006E4, 0x006E7),      # girl-face hook
        (0x03F40, 0x03F80),      # its cave
    ]
    return spans


def residual(spans):
    merged = []
    for lo, hi in sorted(spans):
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    out = []
    for a, b in changed_runs():
        covered = any(lo <= a and b <= hi for lo, hi in merged)
        if not covered:
            out.append((a, b))
    return out


def clean(value):
    """Make a string safe for a spreadsheet cell.

    Strings decoded from the ROM carry the engine's control bytes, and some of the Japanese cells hold leftover bytes
    past the terminator; openpyxl refuses a cell containing a control character. Show them as visible escapes instead of
    dropping them, so the cell still says exactly what the ROM holds.
    """
    if not isinstance(value, str):
        return value
    out = []
    for ch in value:
        o = ord(ch)
        if o < 0x20 or o == 0x7F:
            out.append(f"\\x{o:02X}")
        elif 0xE000 <= o <= 0xF8FF or o in (0xFFFE, 0xFFFF):
            out.append(f"\\u{o:04X}")
        else:
            out.append(ch)
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx")
    ap.add_argument("--md")
    args = ap.parse_args()

    dialogue = dialogue_rows()
    others = menu_texts() + named_rows()
    left = residual(explained_ranges())
    total_changed = sum(b - a for a, b in changed_runs())
    total_left = sum(b - a for a, b in left)
    print(f"dialogue rows changed: {len(dialogue)}")
    print(f"other text entries   : {len(others)}")
    print(f"changed bytes        : {total_changed}; attributed {total_changed - total_left}, residual {total_left}")
    if left:
        for a, b in left[:12]:
            print(f"  residual {a:#07X}..{b:#07X} ({b - a}B) {dump[a:b][:8].hex(' ')} -> {build[a:b][:8].hex(' ')}")

    if args.md:
        out = ["# Every text changed against the Japan dump", "",
               f"Generated by `tools/research/modified_texts.py` from the current build. "
               f"**{len(dialogue)}** dialogue rows, **{len(others)}** other text structures, "
               f"**{total_left}** changed bytes unexplained.", "",
               "## Other text (menu, names, art)", "",
               "| what | detail | addr | Japanese | English |", "|---|---|---|---|---|"]
        for o in others:
            out.append(f"| {o['what']} | {o['detail']} | `{o['addr']:06X}` | {o['jp']} | {o['en']} |")
        Path(args.md).write_text("\n".join(out) + "\n", encoding="utf-8")
        print(f"wrote {args.md}")

    if args.xlsx:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "dialogue"
        ws.append(["#", "addr", "bank", "source", "line", "Japanese (dump)", "English (build)",
                   "slot B", "used B"])
        for i, r in enumerate(dialogue, 1):
            ws.append([i, f"{r['addr']:06X}", r["bank"], r["src"], r["line"], clean(r["jp"]), clean(r["en"]),
                       r["slot"], r["used"]])

        ws2 = wb.create_sheet("other text")
        ws2.append(["#", "what", "detail", "addr", "Japanese (dump)", "English (build)"])
        for i, o in enumerate(others, 1):
            ws2.append([i, clean(o["what"]), clean(o["detail"]), f"{o['addr']:06X}", clean(o["jp"]), clean(o["en"])])

        ws3 = wb.create_sheet("coverage")
        ws3.append(["item", "value"])
        for label, value in [
            ("dialogue rows changed", len(dialogue)),
            ("other text structures", len(others)),
            ("changed bytes in the build", total_changed),
            ("attributed to the structures above", total_changed - total_left),
            ("residual bytes", total_left),
            ("residual runs", len(left)),
        ]:
            ws3.append([label, value])
        ws3.append([])
        ws3.append(["residual run", "dump -> build"])
        for a, b in left:
            ws3.append([f"{a:06X}..{b:06X} ({b - a}B)", f"{dump[a:b][:8].hex(' ')} -> {build[a:b][:8].hex(' ')}"])

        for sheet, widths in ((ws, [5, 8, 6, 14, 6, 60, 60, 7, 7]),
                              (ws2, [5, 26, 40, 8, 44, 44]),
                              (ws3, [34, 40])):
            for cell in sheet[1]:
                cell.font = Font(bold=True)
                cell.fill = PatternFill("solid", fgColor="DDDDDD")
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            for i, w in enumerate(widths, 1):
                sheet.column_dimensions[get_column_letter(i)].width = w
            for row in sheet.iter_rows(min_row=2):
                for cell in row:
                    cell.alignment = Alignment(wrap_text=True, vertical="top")
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = f"A1:{get_column_letter(sheet.max_column)}{sheet.max_row}"

        Path(args.xlsx).parent.mkdir(parents=True, exist_ok=True)
        wb.save(args.xlsx)
        print(f"wrote {args.xlsx}")


if __name__ == "__main__":
    main()
