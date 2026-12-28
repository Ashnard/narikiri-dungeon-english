"""extract.py: pull dialogue and menu strings out of the ROM using the solved character table.

This is the first real build-chain tool (as opposed to `tools/research/`, which only produces evidence). It writes
`script/<bank>.txt` in the project's line format:

    <address> <TAB> <japanese> <TAB> <untranslated/translated>

Unknown codes are written as <XX> rather than guessed, so the translator sees exactly what is unmapped.

    python -X utf8 tools/extract.py                # all text banks -> script/
    python -X utf8 tools/extract.py --bank 39      # one bank
    python -X utf8 tools/extract.py --stats        # how much decodes cleanly
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
SCRIPT = ROOT / "script"
TEXT_BANKS = list(cs.TEXT_BANKS)
# Confirmed map operands. Short reactions and casual speech can fail the
# kana-density or prose tests. The two gift prefixes end inside 05 C8 A1 00.
MAP_EXCEPTIONS = {0x069C5A, 0x069F2C, 0x083959, 0x085214, 0x085D1F, 0x0777BB, 0x0A3F2B}


def is_text(run):
    """A string worth extracting: real Japanese, not binary noise or compressed art.

    The rule lives in `charmap_solved.plausible_text` so the extractor, the roundtrip and the batch exporter cannot
    disagree about what counts as text. Getting this wrong is not cosmetic: bank 71's pointer table and compressed art
    decode to plausible-looking kana, and exporting those would invite a translator to overwrite a pointer table.
    """
    return cs.plausible_text(run)


def bank_strings(data, bank):
    lo = bank * 0x4000
    hi = min(lo + 0x4000, len(data))
    out, start = [], None
    for i in range(lo, hi):
        b = data[i]
        if b == 0x00:
            if start is not None:
                run = data[start:i]
                # NOTE: no `continue` before `start = None` below. An earlier version used continue inside this block,
                # which skipped the reset, glued every following run onto the first one and made whole banks extract as
                # zero strings - bank 5 silently lost all 80 of its descriptions that way.
                if (not cs.is_pointer_record(start, bytes(run))
                        and not cs.is_known_data(start)
                        and cs.in_text_region(start)):
                    # A 16-bit address table can be glued to the front of a real string with no 0x00 between them.
                    # The string is real, it just starts after the table, so record it at that address - writing
                    # English at the table's address would destroy the table.
                    #
                    # IMPORTANT: test the text AFTER the shift, not before. Gating on is_text(whole run) dropped
                    # everything behind a table: bank 3 has a 233-byte run with a 188-byte pointer prefix, and its
                    # 45 bytes of real text vanished because the pointer bytes failed the filter.
                    shift = cs.pointer_prefix_length(data, start)
                    # A run can also open with a length-prefixed DATA record that merely decodes as kana (0x9AC0D is
                    # `2f` + 17 record bytes + `ここは、マーテルのへや です。`). Starting the string at the run's first
                    # byte lets a translation overwrite the record - which desynchronised a graphics walker and made
                    # the copy routine read a 0 length as 65536 bytes (the chest crash). Skip the declared prefix.
                    extra = cs.data_prefix_length(start + shift)
                    address = start + shift + extra
                    body = bytes(run[shift + extra:])
                    if address in MAP_EXCEPTIONS:
                        out.append((address, body))
                    elif is_text(body):
                        # banks 35 and 42 are graphics with a prose island: require a real sentence there
                        if not (cs.needs_prose(address) and not cs.is_prose(body)):
                            out.append((address, body))
            start = None
        elif start is None:
            start = i
    return out


def line_for(addr, run):
    text = cs.decode(run, 0)
    text = text.replace("\n", "\\n")
    return f"{addr:06X}\t{text}\t"


def main():
    ap = argparse.ArgumentParser(description="extract text using the solved charmap")
    ap.add_argument("--bank", type=int, action="append", help="bank number (repeatable)")
    ap.add_argument("--stats", action="store_true", help="report decode coverage instead of writing")
    args = ap.parse_args()

    data = ROM.read_bytes()
    banks = args.bank if args.bank else TEXT_BANKS

    if args.stats:
        total = known = unknown = strings = 0
        for bank in banks:
            for _, run in bank_strings(data, bank):
                strings += 1
                for b in run:
                    total += 1
                    if b in cs.CMAP:
                        known += 1
                    else:
                        unknown += 1
        pct = 100.0 * known / max(1, total)
        print(f"banks: {banks}")
        print(f"strings: {strings}   bytes: {total}   mapped: {known} ({pct:.1f}%)   unmapped: {unknown}")
        missing = sorted({b for bank in banks for _, run in bank_strings(data, bank)
                          for b in run if b not in cs.CMAP})
        print(f"unmapped codes ({len(missing)}): {' '.join(f'{b:02X}' for b in missing)}")
        return

    SCRIPT.mkdir(exist_ok=True)
    written = 0
    keep = set()
    for bank in banks:
        rows = bank_strings(data, bank)
        if not rows:
            continue
        path = SCRIPT / f"bank{bank:03d}.txt"
        keep.add(path.name)
        lines = [f"# bank {bank} - extracted by tools/extract.py; Japanese is verbatim, English goes in column 3",
                 "# <XX> = unmapped code (report it, do not guess)"]
        lines += [line_for(a, r) for a, r in rows]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        written += 1
        print(f"  bank {bank:3d}: {len(rows):4d} strings -> {path.relative_to(ROOT)}")
    # Delete extracts this run did not produce. Without this a bank that stops yielding strings leaves its old file
    # behind, and the inserter then validates translations against a stale table - which is exactly how a stale bank 5
    # kept claiming 0x60 was a backtick after the glyph had been pinned to 男.
    #
    # Only when a FULL extract runs, though: with `--bank 27` this loop would delete every other bank's extract, which is
    # what happened during the bank 27/28 work (the files were recovered from git). A partial run must not police files
    # it was never asked to produce.
    if args.bank:
        print("partial extract: leaving other banks' files alone")
    else:
        for stale in SCRIPT.glob("bank*.txt"):
            if stale.name not in keep:
                stale.unlink()
                print(f"  removed stale {stale.name}")
    print(f"wrote {written} files")


if __name__ == "__main__":
    main()
