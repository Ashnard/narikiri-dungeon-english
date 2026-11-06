"""quality_scan.py: look for defects that are not about line breaks.

`page_check` covers layout and `review_text` covers words that a bad glyph mapping may have eaten. Neither notices the
mechanical mistakes a large batch translation accumulates: doubled words, pages that are only punctuation, trailing
spaces left by the padding pass, or a page that is much shorter than its slot implies it should be.

Each finding prints enough context to judge it, because a doubled "THE" is sometimes intentional ("NO, NO.").

    python -X utf8 tools/quality_scan.py
    python -X utf8 tools/quality_scan.py --limit 40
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

# Laughter and a few set phrases are doubled on purpose in this script (HA HA, HEH HEH, BOSS BOSS), so a repeat is only
# worth reporting when it is not one of these.
LAUGHTER = {"HA", "HEH", "HEE", "HO", "HOO", "BYE", "PRIN", "BOSS", "NO", "YEAH", "THERE"}
WORD = re.compile(r"\b([A-Z]{2,})\s+\1\b")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=60)
    args = ap.parse_args()

    findings = []
    for _, _, addr, _, en in ins.load_translations():
        pages = en.split("|")
        for i, page in enumerate(pages, 1):
            body = page
            if not body.strip():
                findings.append((addr, i, "empty page", repr(page)))
                continue
            if body != body.rstrip():
                findings.append((addr, i, "trailing space", repr(body)))
            letters = re.sub(r"\{[0-9A-Fa-f]+\}", "", body)
            if letters.strip() and not re.search(r"[A-Z]", letters):
                findings.append((addr, i, "no letters (symbols only)", repr(body)))
            m = WORD.search(body)
            if m and m.group(1) not in LAUGHTER:
                findings.append((addr, i, f"doubled word {m.group(1)!r}", repr(body[:40])))
            if "  ," in body or " ." in body or ",," in body:
                findings.append((addr, i, "stray punctuation spacing", repr(body[:40])))
            if re.search(r"\.\s*\.", body) and "..." not in body:
                findings.append((addr, i, "double period", repr(body[:40])))

    kinds = {}
    for _, _, kind, _ in findings:
        kinds[kind.split()[0]] = kinds.get(kind.split()[0], 0) + 1
    print(f"{len(findings)} finding(s): {kinds}\n")
    for addr, page, kind, sample in findings[: args.limit]:
        print(f"{addr:06X} p{page}  {kind}\n      {sample}")


if __name__ == "__main__":
    main()
