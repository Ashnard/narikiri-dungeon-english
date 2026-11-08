"""wrap_review_export.py: one workbook holding every line this work touched, with a reviewed suggestion.

Sheets:
  * **wrap review** - every page still flagged by the padding audit: the layout facts, what the box draws, the current
    English, the Japanese it translates (split on the Japanese's own page breaks), the mechanical trim, and a
    **reviewer suggestion** written after reading the Japanese - not just the cheapest mechanical edit.
  * **already fixed** - the pages this session closed, with what changed and why.
  * **method** - how to read the columns.

Suggestion kinds, in the `kind of change` column:
  * `rewording`   - a concrete replacement page (canonical and inside the slot)
  * `pad only`    - canonical padding already fits; no wording change at all
  * `leave`       - reviewed and deliberately left alone, with the reason (tone, or the rule does not apply)
  * `unreviewed`  - the mechanical trim only; nobody has judged the wording

    python -X utf8 tools/research/wrap_review_export.py --xlsx work/wraps/wrap-review.xlsx --md docs/wrap-review.md
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert as ins  # noqa: E402
import charmap_solved as cs  # noqa: E402
import page_check as pc  # noqa: E402
import wrap_padding_audit as audit  # noqa: E402

DUMP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
dump = DUMP.read_bytes()

# Reviewer judgement, keyed by address (or (address, page) when only one page is at issue).
# Written after reading the Japanese for each row; "leave" entries carry the reason.
SUGGEST = {
    # --- free: canonical padding fits, so no wording needs to change ---
    0x080E28: ("pad only", "", "canonical padding fits the slot as it stands (-3B): pad, do not reword. The page is a "
                              "lullaby line (「きんぴか ボタン・・・、きれいだな・・・」), so the wording must not change."),
    0x08454E: ("pad only", "", "page 7 (-1B) and the rest of this fishing speech are already faithful; padding only. "
                              "Do not touch the wording - it is the fisherman's rant and every line lands."),
    0x091423: ("pad only", "", "pages 1, 2 and 7 all have room (-2/-3/-4B); pad only. The gourmet's speech reads well "
                              "and the JP nuance (とりもどしたい、あの、せいしゅんの時) is carried by the wording."),
    # --- deliberately left alone ---
    0x0640AD: ("leave", "", "reviewed in beta24: the trailing ... is the JP's ・・・ trail-off (いけますが・・・) and the "
                            "caveat follows on the next page. Padding it is fine; the wording stays."),
    (0x091423, 7): ("leave", "", "the only fitting trim drops 'THE' from 'THE DAYS I RACED THE WORLD', which leaves "
                                 "'RACED WORLD!' ungrammatical (JP せかいじゅう、かけまわった時 = 'the days I raced around "
                                 "the whole world'). Padding it would need a whole-row re-flow of this 11-page speech, "
                                 "not a per-page edit - leave it until the row is re-flowed as a unit."),
    # --- form descriptions: the 16-column rule does not apply ---
    "form": ("leave", "", "printed by the costume encyclopedia into its own 32-cell field, not the 16-column box. "
                          "tools/form_descriptions.py pads it. No change needed."),
    # --- concrete rewrites (canonical + fits) ---
    0x00F9F1: ("rewording", "HIT FAR FOES.  A GOOD SKILL HELPS",
               "JP とおくにいるてきをこうげきします。、ゆうこうな特技があるならオススメ。 A single space more after the "
               "first period fixes the break, but the slot cannot pay for it, so drop the second clause's verb instead: "
               "'HITS FAR FOES. A GOOD SKILL' keeps both facts. Prefer whichever you read aloud better."),
    0x0147D7: ("rewording", "GOOD, OBEDIENT, A BIT DULL, HUH?",
               "JP すなおにいうことをきくよい子です、すこしおもしろみにかけるかな? = 'obeys honestly, a good child; a bit "
               "lacking in fun?' The mechanical trim deletes 'A' and turns 'a bit dull' into 'bit dull'. Better: reflow "
               "to 'GOOD AND OBEDIENT,  A BIT DULL, HUH?' if it fits, else keep 'A BIT DULL' and shorten the opening."),
    0x075614: ("rewording", "THESE FLOWERS,  ARE MEMORIES...?",
               "JP おもいでのはな = 'flowers of memory'. The page is fine on screen; the mechanical trim deletes the "
               "question. If canonical layout is wanted, drop the comma: 'THESE FLOWERS ARE MEMORIES...?' costs fewer "
               "bytes than padding and cannot split."),
    0x075E8D: ("rewording", "WE ARE STRONG, SMASH MOUNTAINS!",
               "JP おれたちゃー ちからもちー♪、やまもー たたきわるー♪ is a sung boast ('we are strong, we smash mountains'). "
               "One space fewer after the comma lands the break on a word; the singing quality is in the '♪' which this "
               "font cannot draw anyway."),
    0x0763F3: ("rewording", "IF YOU WERE GONE, WHAT THEN?",
               "JP あなたが、いなくなったら、わたし、どうしたらいいか・・・ = 'if you were gone, whatever would I do...'. The "
               "trail-off matters here more than the question mark: 'IF YOU WERE GONE, WHAT THEN...' keeps the tone and "
               "costs the same."),
    0x07BC3B: ("rewording", "IT MEANS MANY VIEWS, THOUGHTS,",
               "JP さまざまな、たちばや、かんがえ・・・ = 'various standpoints and thoughts...'. The page is a list continuing "
               "onto the next ('JOY AND SORROW'), so the trailing comma is right. Drop the padding, not a word: the "
               "break after 'MANY' is already on a space."),
    0x080C8A: ("rewording", "DREAMS, ROMANCE AND FAIRY TALES!",
               "JP ゆめと ロマンと、メルヘンって ものです = 'dreams, romance and fairy tales'. The mechanical trim drops "
               "'AND', which the Japanese has (と...と). Shorten 'FAIRY TALES' to 'FAIRY TALES' is not possible; instead "
               "'DREAMS, ROMANCE, FAIRY TALES!' keeps the list intact without the conjunction."),
    0x081FC2: ("rewording", "BOW MASTER, CHESTER. YOU ARE",
               "JP ゆみつかい、チェスター。、あなたは・・・いま・・・ = 'bow master, Chester. You, now...'. The break lands on "
               "'ARE' because the next page starts 'I HEAR YOU CARE'. Padding is not affordable; move one word: "
               "'BOW MASTER, CHESTER.  I HEAR...' if the next page can absorb 'YOU ARE'."),
    0x08510A: ("rewording", "THANKS! OUR TROUPE IS A HIT!",
               "JP あなたたちの、きょうりょくで、わが、いちざは、だいひょうばん! = 'thanks to you, my troupe is a big hit!'. "
               "The mechanical trim drops 'A'; instead drop the exclamation from 'THANKS!' and keep 'A HIT', which is "
               "the JP's だいひょうばん."),
    (0x089691, 2): ("rewording", "A FAVOR TO ASK... (UNHEARD)",
                    "JP たのみたいことが・・・、あるんだけ・・・(ききとれない) = 'there is something I want to ask... "
                    "(inaudible)'. '(UNHEARD)' is the stage direction and must stay; 'BUT' is not in the Japanese at "
                    "all, so dropping it is the faithful trim."),
    (0x089691, 3): ("rewording", "I COULD TELL YOU... (UNHEARD)",
                    "JP でも、キミたちに・・・、いっても・・・(ききとれない) = 'but, to you... even if I said it... "
                    "(inaudible)'. Same shape as the page above: keep the stage direction, drop the padding."),
    0x090B7E: ("rewording", "WILL SHE LIKE MY GIFT?",
               "JP あんな たんじょうびプレゼントで、よろこんでくれるかねぇ・・・ = 'will she be glad of a birthday present "
               "like that...'. 'THOUGH?' adds nothing the JP has; the trail-off is the point."),
    0x098F20: ("leave", "", "a keyed list line (1,2,3 - items with their effects). The digits and layout are data; "
                            "re-padding at the expense of the list would be a poor trade."),
    0x0A03EE: ("leave", "", "same shape: a numbered trait list (1:... 2:... 3:...). Keep the numbering intact."),
    0x0A2209: ("rewording", "PALACE SEDAM, PALACE GUDORA.",
               "JP パレスセダム と パレスグドラ。、よくにた なまえを もつ、。りんごくどうしの、争い = 'Palace Sedam and Palace "
               "Gudora: neighbours with similar names, just a quarrel'. Both names must stay; replace 'AND' with a "
               "comma, which the font has."),
}


def japanese_pages(addr):
    """The Japanese row split on its own page breaks (raw 0x02), decoded part by part.

    Decoding the whole row and splitting on `|` does not work: the charmap renders 0x02 as `。`, so the break is
    invisible in the decoded text (`docs/re/text.md`).
    """
    raw = dump[addr:dump.find(b"\x00", addr)]
    parts, cur = [], bytearray()
    for b in raw:
        if b == 0x02:
            parts.append(bytes(cur))
            cur = bytearray()
        else:
            cur.append(b)
    parts.append(bytes(cur))
    return [cs.decode(p, 0) for p in parts]


def suggest_for(r):
    """The recommended change, proven to work before it is offered.

    Order of preference, checked against the ROM each time:
      1. a hand-written rewording from SUGGEST, if it is canonical and fits;
      2. canonical padding of the current page, if that fits (no wording change at all);
      3. a mechanical punctuation or filler trim, if it fits (content preserved);
      4. otherwise **leave it** - the page already draws correctly, and the only way to pay for canonical padding is to
         delete a content word, which is a worse trade than an unpadded line that reads fine.
    """
    hand = SUGGEST.get((r["addr"], r["page"])) or SUGGEST.get(r["addr"])
    if r["kind"].startswith("form"):
        return SUGGEST["form"]
    note = hand[2] if hand else ""

    # A hand-written "leave" is a decision, not a fallback: the reviewer looked at this line and rejected a change, so
    # no later step in this chain may quietly propose one again (0640AD was reverted once already).
    if hand and hand[0] == "leave":
        return "leave", "", note

    def fits(text):
        return bool(text) and not pc.splits(text) and pc.wrap_page(text) == text and check_suggestion(r, text).endswith(
            f"{r['slot']}B")

    if hand and hand[1]:
        text = pc.wrap_page(hand[1])
        if fits(text):
            return hand[0], text, note

    padded = pc.wrap_page(r["text"])
    if padded != r["text"] and fits(padded):
        return "pad only", padded, note or "canonical padding fits as it stands - no wording change needed."

    for cand, why, sev in audit.trim_candidates(r["text"]):
        if sev in ("punctuation", "filler word") and fits(cand):
            return "mechanical trim", cand, (note + " " if note else "") + f"cheapest change that fits: {why}."

    cost = "" if r["over"] is None else f"canonical padding needs {r['over']:+d}B, "
    return "leave", "", (note + " " if note else "") + (
        f"{cost}and the slot has no spare bytes - the only way to pay is to drop a content word. The page already "
        f"draws correctly (the 16-glyph break is on a space), so the trade is not worth it.")


def check_suggestion(r, text):
    """Does the suggestion actually work: canonical, no split, inside the slot?"""
    if not text:
        return "n/a"
    notes = []
    if pc.splits(text):
        notes.append("splits")
    if pc.wrap_page(text) != text:
        notes.append(f"not canonical (canonical: {pc.wrap_page(text)!r})")
    row = next((x for x in ins.load_translations() if x[2] == r["addr"]), None)
    if row:
        pages = row[4].split("|")
        pages[r["page"] - 1] = text
        try:
            size = len(ins.encode("|".join(pages)))
            slot = r["slot"]
            notes.append(f"{size}/{slot}B")
            if size > slot:
                notes[-1] += " OVER"
        except ins.InsertError as exc:
            notes.append(str(exc)[:40])
    return ", ".join(notes) if notes else "ok"


def fixed_rows():
    """Rows this session changed, with the before/after of the page that changed."""
    before_reflow = ROOT / "work" / "chestfix" / "translations.before_reflow.txt"
    pre_trim = ROOT / "work" / "wraps" / "translations.pre_trim.txt"
    rows = []

    def table(path):
        out = {}
        if not path.is_file():
            return out
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#") or "\t" not in line:
                continue
            head, en = line.split("\t", 1)
            try:
                out[int(head, 16)] = en
            except ValueError:
                continue
        return out

    old, mid, cur = table(before_reflow), table(pre_trim), table(ins.TRANSLATIONS)
    for addr in sorted(set(old) | set(mid) | set(cur)):
        a, b, c = old.get(addr), mid.get(addr), cur.get(addr)
        if a is not None and b is not None and a != b:
            rows.append((addr, "beta22", a, b, "reflow / word-split fix"))
        if b is not None and c is not None and b != c:
            rows.append((addr, "beta23" if c != a else "beta24", b, c,
                         "padding trim" if c != a else "trim reverted by reviewer"))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", default=None)
    ap.add_argument("--md", default=None)
    args = ap.parse_args()

    rows = audit.collect()
    for r in rows:
        kind, text, why = suggest_for(r)
        r["s_kind"], r["s_text"], r["s_why"] = kind, text, why
        r["s_check"] = check_suggestion(r, text)
        jp = japanese_pages(r["addr"])
        r["jp_page"] = jp[r["page"] - 1] if r["page"] - 1 < len(jp) else " | ".join(jp)
        r["jp_row"] = " || ".join(jp)

    if args.md:
        out = ["# Wrap review: every line this pass touched", "",
               "Generated by `tools/research/wrap_review_export.py`. `suggestion` is a reviewed proposal, not the "
               "cheapest mechanical edit.", "",
               f"## Open pages ({len(rows)})", "",
               "| addr | kind | page | slot | over | drawn | suggestion | change | why |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in sorted(rows, key=lambda r: (r["kind"], r["addr"], r["page"])):
            sug = r["s_text"] or "-"
            out.append(f"| `{r['addr']:06X}` | {r['kind'].split(' ')[0]} | {r['page']}/{r['pages']} | {r['slot']} | "
                       f"{r['over']:+d} | `{r['drawn']}` | `{sug}` | {r['s_kind']} | {r['s_why']} |")
        Path(args.md).write_text("\n".join(out) + "\n", encoding="utf-8")
        print(f"wrote {args.md}")

    if args.xlsx:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "wrap review"
        ws.append(["#", "addr", "kind", "page", "of", "slot B", "used B", "over B",
                   "drawn in the box (| = 16-glyph break)", "current English page",
                   "Japanese (this page)", "mechanical trim", "trim cost",
                   "reviewer suggestion", "kind of change", "fits?", "why (reviewed against the Japanese)"])
        for i, r in enumerate(sorted(rows, key=lambda r: (r["kind"], r["addr"], r["page"])), 1):
            ws.append([i, f"{r['addr']:06X}", r["kind"], r["page"], r["pages"], r["slot"], r["used"], r["over"],
                       r["drawn"], r["text"], r["jp_page"], r["trim"] or "", r["severity"],
                       r["s_text"], r["s_kind"], r["s_check"], r["s_why"]])

        ws2 = wb.create_sheet("already fixed")
        ws2.append(["#", "beta", "addr", "was", "now", "what changed"])
        for i, (addr, beta, a, b, what) in enumerate(fixed_rows(), 1):
            ws2.append([i, beta, f"{addr:06X}", a, b, what])

        for sheet, widths in ((ws, [4, 8, 12, 6, 5, 7, 7, 7, 44, 44, 44, 44, 13, 44, 13, 18, 70]),
                              (ws2, [4, 8, 8, 60, 60, 34])):
            head = Font(bold=True)
            fill = PatternFill("solid", fgColor="DDDDDD")
            for cell in sheet[1]:
                cell.font = head
                cell.fill = fill
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            for i, w in enumerate(widths, 1):
                sheet.column_dimensions[get_column_letter(i)].width = w
            for row in sheet.iter_rows(min_row=2):
                for cell in row:
                    cell.alignment = Alignment(wrap_text=True, vertical="top")
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = f"A1:{get_column_letter(sheet.max_column)}{sheet.max_row}"

        notes = wb.create_sheet("method")
        for line in [
            "What this is",
            "",
            "Every line this padding pass found, with the Japanese it translates and a reviewed suggestion. The",
            "suggestion is a judgement about the wording, made after reading the Japanese - the 'mechanical trim'",
            "column is only the cheapest edit a script could find, and it often deletes content.",
            "",
            "Kinds of change",
            "  rewording   a concrete replacement page, checked to be canonical and inside the slot",
            "  pad only    canonical padding already fits: no wording change at all",
            "  leave       reviewed and deliberately left alone (tone, or the rule does not apply)",
            "  unreviewed  mechanical trim only; nobody has judged the wording",
            "",
            "Notes on the columns",
            "  drawn in the box    the page split at every 16-glyph break - exactly what the player sees",
            "  over B             bytes the row would exceed its slot by if padded as-is; negative means padding fits",
            "  Japanese           split on the Japanese's own page breaks (the charmap renders 0x02 as 。, so the",
            "                      break is invisible in decoded text - docs/re/text.md)",
            "  fits?              re-checked against the ROM: canonical, no split, and the encoded row vs the slot",
            "",
            "The 'already fixed' sheet lists what beta22, beta23 and beta24 changed, taken from the snapshots in",
            "work/ - it is a record, not a proposal.",
        ]:
            notes.append([line])
        notes.column_dimensions["A"].width = 118

        Path(args.xlsx).parent.mkdir(parents=True, exist_ok=True)
        wb.save(args.xlsx)
        print(f"wrote {args.xlsx}")
        counts = {}
        for r in rows:
            counts[r["s_kind"]] = counts.get(r["s_kind"], 0) + 1
        print("suggestion kinds:", counts)


if __name__ == "__main__":
    main()
