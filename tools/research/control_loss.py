"""control_loss.py: find translated strings whose Japanese held 0x01/0x02 but whose English dropped them.

**0x01 and 0x02 are control codes, not punctuation.** The text engine dispatches 0x00-0x06 through a jump table at
bank 5 CPU 0x4094 (docs/re/text.md, "The dialogue is a state machine"):

    0x00  end of string (or chain to the next one)
    0x01  line break - the same target as the automatic 16-column wrap
    0x02  page advance - writes 0x01 back at the text pointer and returns to the caller
    0x03-0x06  parameterised controls (widths in charmap_solved.CONTROL_WIDTH)

But `charmap_solved.CMAP` maps 0x01 -> `、` and 0x02 -> `。`. A decoded row therefore shows Japanese *punctuation* exactly
where the engine sees *structure*, and a translator naturally replaces it with English punctuation - which deletes the
control. The dialogue state machine (bank 1 CPU 0x4CDB) reads the character at the text pointer and branches on it
(0x00 -> state 6, 0x01 -> state 8, 0x02 -> 0x4D0D), so a string that lost its controls takes a different state path than
the Japanese did. That is the class of defect behind the chest crash in `docs/status.md`.

This tool is the audit for the fix pass: it lists what was lost, per bank, so the structure can be restored with the
`{01}` / `{02}` raw-byte tokens that `insert.encode` already supports.

    python -X utf8 tools/research/control_loss.py                 # summary per bank
    python -X utf8 tools/research/control_loss.py --list --bank 38
    python -X utf8 tools/research/control_loss.py --list --lost-only
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

DUMP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"


def corpus_rows():
    """[(addr, japanese_column, english_column, file)] for every translated row."""
    rows = []
    for path in sorted((ROOT / "script").glob("bank*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#") or "\t" not in line:
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            try:
                addr = int(parts[0], 16)
            except ValueError:
                continue
            rows.append((addr, parts[1], parts[2], path.name))
    return rows


def measure(dump, rows):
    """[(addr, n01_jp, n02_jp, n01_en, n02_en, jp_col, en_col, file)]; only strings that had a control."""
    out = []
    for addr, jp_col, en_col, bank_file in rows:
        end = dump.find(b"\x00", addr)
        if end < 0:
            continue
        raw = dump[addr:end]
        n01, n02 = raw.count(0x01), raw.count(0x02)
        if not (n01 or n02):
            continue
        out.append((addr, n01, n02, jp_col, en_col, bank_file))
    return out


def main():
    ap = argparse.ArgumentParser(description="strings whose 0x01/0x02 controls were dropped")
    ap.add_argument("--list", action="store_true", help="list every affected row")
    ap.add_argument("--bank", type=int, help="only this bank")
    ap.add_argument("--lost-only", action="store_true", help="only rows that lost a control")
    args = ap.parse_args()

    dump = DUMP.read_bytes()
    built = BUILD.read_bytes()
    rows = measure(dump, corpus_rows())
    print(f"strings whose Japanese holds 0x01 or 0x02: {len(rows)} "
          f"(0x01: {sum(1 for r in rows if r[1])}, 0x02: {sum(1 for r in rows if r[2])})")

    per_bank, lost, kept = {}, 0, 0
    detail = []
    for addr, n01, n02, jp_col, en_col, bank_file in rows:
        bank = addr // 0x4000
        if args.bank is not None and bank != args.bank:
            continue
        bend = built.find(b"\x00", addr)
        eng = built[addr:bend]
        e01, e02 = eng.count(0x01), eng.count(0x02)
        dropped = (n01 - e01) + (n02 - e02)
        if dropped:
            lost += 1
        else:
            kept += 1
        entry = per_bank.setdefault(bank, [0, 0])
        entry[0] += 1
        if dropped:
            entry[1] += 1
        detail.append((addr, bank, n01, n02, e01, e02, jp_col, en_col))

    print(f"\n{'bank':>5} {'strings':>8} {'lost':>6}")
    for bank in sorted(per_bank):
        total, dropped = per_bank[bank]
        print(f"{bank:5d} {total:8d} {dropped:6d}")
    print(f"\nwith a control still present in the built English: {kept}   dropped: {lost}")

    if args.list:
        print()
        for addr, bank, n01, n02, e01, e02, jp_col, en_col in detail:
            if args.lost_only and not ((n01 - e01) + (n02 - e02)):
                continue
            print(f"  {addr:06X} bank {bank:3d}  jp 01x{n01} 02x{n02} -> en 01x{e01} 02x{e02}")
            print(f"    jp: {jp_col[:70]}")
            print(f"    en: {en_col[:70]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
