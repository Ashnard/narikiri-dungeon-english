"""merge_vwf_batch.py: merge a creative-pass batch into the corpus and lay it out for the 128 px line.

Input: `work/tl/<batch>.out.tsv` (`ADDR <TAB> ENGLISH`), one row per address in the batch, in any order. The English is
*flowing* words with single spaces and `|` for a page break - the line breaks are this tool's job, not the translator's.

For every row:
  1. the same rules as the build (`insert.encode`, the slot, the Japanese page count) - a row that fails is reported and
     left alone;
  2. the layout: `tools/reflow_vwf.py`'s word wrap, which inserts the `{01}` line breaks;
  3. the result is checked again (slot, no automatic mid-word break, no line starting at or past 128 px);
  4. it is written to the file the row lives in - `script/manual.txt` for a hand-repaired row, `script/translations.txt`
     otherwise - so the manual overrides keep winning.

    python -X utf8 tools/merge_vwf_batch.py work/tl/vwf040a.out.tsv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert as ins            # noqa: E402
import merge_batch              # noqa: E402
import page_check as pc         # noqa: E402
import reflow_vwf               # noqa: E402


def read_out(path: Path) -> dict[int, str]:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("ADDR"):
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        try:
            addr = int(parts[0], 16)
        except ValueError:
            continue
        rows[addr] = "\t".join(parts[1:]).rstrip("\r")
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_tsv", nargs="+")
    args = ap.parse_args()

    dump = ins.ROM.read_bytes()
    new: dict[int, str] = {}
    for path in args.out_tsv:
        new.update(read_out(Path(path)))

    manual_addrs = set()
    if ins.MANUAL.is_file():
        for line in ins.MANUAL.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                manual_addrs.add(int(line.split("\t")[0], 16))
            except (ValueError, IndexError):
                continue

    rejected: list[tuple[int, str]] = []
    valid: dict[int, str] = {}
    for addr, en in new.items():
        true_addr = merge_batch.real_start(dump, addr)
        end = dump.find(b"\x00", true_addr)
        slot = end - true_addr
        pages = dump[true_addr:end].count(0x02) + 1
        try:
            enc = ins.encode(en)
        except ins.InsertError as exc:
            rejected.append((true_addr, f"{exc}"))
            continue
        if len(enc) > slot:
            rejected.append((true_addr, f"needs {len(enc)} bytes, slot is {slot}"))
            continue
        if enc.count(0x02) != pages - 1:
            rejected.append((true_addr, f"has {enc.count(0x02)} page breaks, the Japanese has {pages - 1}"))
            continue
        laid_out = []
        bad = None
        for page in en.split("|"):
            page_out = reflow_vwf.reflow_page(page)
            if page_out is None:
                bad = f"a word cannot fit one {pc.LINE_PX} px line: {page[:40]!r}"
                break
            laid_out.append(page_out)
        if bad:
            rejected.append((true_addr, bad))
            continue
        candidate = "|".join(laid_out)
        if len(ins.encode(candidate)) > slot:
            rejected.append((true_addr, f"after layout needs {len(ins.encode(candidate))} bytes, slot is {slot}"))
            continue
        # Per PAGE, not on the joined row: `|` is a page break, not a glyph, and page_check measures a page.
        if any(pc.splits(page) or pc.overlong(page) for page in laid_out):
            rejected.append((true_addr, "the layout would break inside a word at 128 px"))
            continue
        valid[true_addr] = candidate

    if not valid:
        print("nothing valid to merge")
    changed = 0
    mid_string: list[int] = []
    for path in (ins.TRANSLATIONS, ins.MANUAL):
        if not path.is_file():
            continue
        out = []
        here_count = 0
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                out.append(line)
                continue
            parts = line.split("\t")
            try:
                addr = int(parts[0].strip(), 16)
            except ValueError:
                out.append(line)
                continue
            if addr in new and merge_batch.real_start(dump, addr) != addr:
                mid_string.append(addr)
                out.append(line)
                continue
            here = addr in valid and ((path is ins.MANUAL and addr in manual_addrs)
                                      or (path is ins.TRANSLATIONS and addr not in manual_addrs))
            if not here:
                out.append(line)
                continue
            out.append(f"{addr:06X}\t{valid[addr]}")
            here_count += 1
        if here_count:
            path.write_text("\n".join(out) + "\n", encoding="utf-8")
            changed += here_count
    print(f"merged {changed} row(s) into the corpus")
    if mid_string:
        print(f"skipped {len(mid_string)} row(s) whose extract address is mid-string "
              f"(the Japanese prefix would stay on screen; needs a re-home/pointer audit):")
        for addr in mid_string[:10]:
            print(f"  {addr:06X} -> {merge_batch.real_start(dump, addr):06X}")
    if rejected:
        print(f"REJECTED {len(rejected)} row(s):")
        for addr, why in rejected[:20]:
            print(f"  {addr:06X}  {why}")
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
