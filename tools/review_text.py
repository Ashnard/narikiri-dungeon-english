"""review_text.py: catch translations that dropped meaning because a glyph was mis-mapped.

The character table has been wrong four times in ways that made a *word* look like *punctuation*, so translators
reasonably dropped it:

    0x40 was handed out as "@"   -> it is 供  (子供 = child)
    0x60/0x61 as "`" and "a"     -> they are 男 / 女
    0x5B-0x5F as "[ \\ ] ^ _"    -> they are 特 技 村 町 塔  (村 = village, 塔 = tower)

Anything translated before the fix had the chance to lose that word. This tool lists those lines so a human can check
the English actually carries the concept, rather than trusting the merge.

    python -X utf8 tools/review_text.py              # lines whose Japanese uses a once-mis-mapped glyph
    python -X utf8 tools/review_text.py --all        # every translation, JP beside EN
    python -X utf8 tools/review_text.py --suspect    # only lines where the English looks too short
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402

# glyph -> words the English should contain if the concept survived. Plurals and inflections are listed explicitly:
# an earlier version only had "WOMAN" and so flagged "WOMEN TRAIN HARD" as a dropped word.
CONCEPTS = {
    "村": ("VILLAGE", "TOWN", "HAMLET"),
    "町": ("TOWN", "VILLAGE", "STREET"),
    "塔": ("TOWER", "SPIRE"),
    "特": ("SPECIAL", "TIP", "ONLY", "EXTRA"),
    "技": ("SKILL", "TECHNIQUE", "MOVE", "ART", "TRICK"),
    "供": ("CHILD", "KID", "BOY", "GIRL", "SON", "DAUGHTER", "CHILDREN", "KIDS"),
    "男": ("MAN", "MEN", "BOY", "BOYS", "MALE", "HE", "HIM", "HIS"),
    "女": ("WOMAN", "WOMEN", "GIRL", "GIRLS", "FEMALE", "SHE", "HER", "LADY"),
    "年": ("YEAR", "YEARS", "AGE", "OLD"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--suspect", action="store_true")
    args = ap.parse_args()

    data = ins.ROM.read_bytes()
    rows = ins.load_translations()
    flagged = short = 0
    for name, lineno, addr, _, en in rows:
        end = data.find(b"\x00", addr)
        jp = cs.decode(data, addr, end - addr + 1) if end > addr else ""
        hits = [ch for ch in CONCEPTS if ch in jp]
        missing = [ch for ch in hits if not any(w in en.upper() for w in CONCEPTS[ch])]
        if args.suspect:
            slot = end - addr
            if len(en) < slot * 0.45:
                short += 1
                print(f"{addr:06X} slot={slot:2d} used={len(en):2d}  JP: {jp[:40]!r}\n"
                      f"{'':6} {'':13}  EN: {en!r}")
            continue
        if args.all or missing:
            if missing:
                flagged += 1
                print(f"{addr:06X}  lost={''.join(missing)}  JP: {jp[:44]!r}\n"
                      f"{'':6}  EN: {en!r}")
            elif args.all:
                print(f"{addr:06X}  JP: {jp[:44]!r}\n{'':6}  EN: {en!r}")

    if args.suspect:
        print(f"\n{short} translations use less than 45% of their slot")
    elif not args.all:
        print(f"\n{flagged} translation(s) look like they lost a word to a once-mis-mapped glyph")


if __name__ == "__main__":
    main()
