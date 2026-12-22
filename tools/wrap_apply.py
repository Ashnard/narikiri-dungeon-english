"""wrap_apply.py: validate and merge a wrap-fix batch.

A wrap fix has to satisfy everything a normal translation does (verified characters, page count, byte budget) PLUS the
point of the exercise: glyph 16 of every page must be a space or the page end. This checks all of it before merging, so
a batch that does not actually fix the wrap is refused rather than quietly changing text for nothing.

    python -X utf8 tools/wrap_apply.py work/tl/w01.out.tsv --dry-run
    python -X utf8 tools/wrap_apply.py work/tl/w01.out.tsv
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert as ins  # noqa: E402
import nd  # noqa: E402
import page_check as pc  # noqa: E402


def load_batch(path):
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        if not line.strip():
            continue
        parts = line.split("\t")
        rows[int(parts[0], 16)] = {"slot": int(parts[1]), "pages": int(parts[2])}
    return rows


def load_output(path):
    """The translated batch:`ADDR <TAB> ENGLISH`, with or without a header line."""
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.strip().upper().startswith("ADDR"):
            continue
        addr_s, _, en = line.partition("\t")
        try:
            rows[int(addr_s, 16)] = en
        except ValueError:
            continue
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output", help="the translated ADDR<TAB>ENGLISH file")
    ap.add_argument("--batch", required=True, help="the exported batch, for SLOT and PAGES")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    batch = load_batch(Path(args.batch))
    answers = load_output(Path(args.output))
    data = nd.ROM.read_bytes()
    existing = {r[2]: r[4] for r in ins.load_translations()}

    ok, bad = {}, []
    for addr, en in answers.items():
        info = batch.get(addr)
        if info is None:
            bad.append((addr, "not in the batch"))
            continue
        if addr not in existing:
            bad.append((addr, "not an existing translation"))
            continue
        if en.count("|") + 1 != info["pages"]:
            bad.append((addr, f"page count {en.count('|') + 1} != {info['pages']}"))
            continue
        try:
            used = len(ins.encode(en))
        except ins.InsertError as exc:
            bad.append((addr, str(exc)))
            continue
        if used > info["slot"]:
            bad.append((addr, f"{used} bytes > slot {info['slot']}"))
            continue
        # check EVERY 16-glyph boundary: a page longer than 32 glyphs scrolls, and its third line starts at 32
        wraps = []
        for i, page in enumerate(en.split("|"), 1):
            g = pc.glyphs(page)
            for boundary in range(pc.LINE, g, pc.LINE):
                if pc.glyph_at(page, boundary - 1) not in (" ", ""):
                    wraps.append(f"{i}@{boundary}")
                    break
        if wraps:
            bad.append((addr, f"still wraps mid-word on page/boundary {wraps}"))
            continue
        ok[addr] = en

    print(f"{len(ok)} line(s) fix their wrap and fit; {len(bad)} rejected")
    for addr, why in bad[:20]:
        print(f"   {addr:06X}  {why}")
    if args.dry_run:
        return
    if not ok:
        print("nothing to merge")
        return

    merged = 0
    for path in (ins.MANUAL, ins.TRANSLATIONS):
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        out, touched = [], False
        for line in lines:
            if line.strip() and not line.lstrip().startswith("#"):
                try:
                    addr = int(line.split("\t")[0], 16)
                except ValueError:
                    addr = None
                if addr in ok:
                    line = f"{addr:06X}\t{ok[addr]}"
                    touched = True
                    merged += 1
                    del ok[addr]
            out.append(line)
        if touched:
            path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"merged {merged} line(s)")


if __name__ == "__main__":
    main()
