"""merge_batch.py: merge a linted `<batch>.out.tsv` into script/translations.txt.

Only lines that pass `tools/lint_batch.py` are merged - the merge re-runs the same checks so a bad line can never
reach the build. Existing translations for an address are replaced, so re-merging is safe.

    python -X utf8 tools/merge_batch.py work/tl/bank039.out.tsv
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import insert as ins  # noqa: E402

sys.path.insert(0, str(ROOT / "tools" / "research"))
import charmap_solved as cs  # noqa: E402

TRANSLATIONS = ins.TRANSLATIONS


def read_rows(path):
    rows = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("ADDR"):
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        try:
            addr = int(parts[0], 16)
        except ValueError:
            continue
        # Only the line ending is removed. A translator may end or start a fragment with a space on purpose - the
        # engine concatenates fragments, so "SAVE DATA WILL " + "BE LOST. OK?" depends on that boundary. Stripping
        # here silently ran 38 words together on the first bank-2 batch.
        rows[addr] = "\t".join(parts[1:]).rstrip("\r")
    return rows


def real_start(data, addr):
    """The address of the string that contains `addr`.

    Batches export the address the extractor recorded at the time. If the extractor's idea of where a string starts
    later moves - a pointer-prefix detector tightened, a text region adjusted - an old batch's address points into the
    middle of that string. Writing there would splice English into the middle of a Japanese sentence, so every merge
    re-homes the address to the true start first.

    The walk back to the previous 0x00 is not enough on its own: the extractor also skips a *glued prefix* at the run's
    front - a 16-bit address table with no 0x00 before the text (`pointer_prefix_length`), or a declared length-prefixed
    DATA record (`data_prefix_length`). A row whose run opens with such a prefix is already addressed at the true string
    start, so the prefix must be added back or the merge would refuse a perfectly good row. That false positive cost a
    round: 0x0928E7 looked like a mid-string address until the prefix turned out to be a 6-byte pointer table.

    A run can also begin with *code* that has no 0x00 for a hundred bytes (0x004D26 sits behind 102 bytes of
    instructions), so a walk-back that does not cross plausible text is not a re-home - it is just the previous run's
    end. Only a splice through real text is re-homed.
    """
    s = addr
    while s > 0 and data[s - 1] != 0x00:
        s -= 1
    shift = cs.pointer_prefix_length(data, s)
    extra = cs.data_prefix_length(s + shift)
    true = s + shift + extra
    if true != addr and not cs.plausible_text(bytes(data[s:addr])):
        return addr
    return true


def validate(addr, en):
    """Raise ValueError when a translation would be rejected by the build.

    The merge must apply the same rules as `insert.py`, otherwise a batch with errors is merged and the failure only
    surfaces at build time - which happened once: 19 rows containing hyphens (no hyphen glyph exists) and missing page
    breaks went straight into translations.txt.
    """
    data = ins.ROM.read_bytes()
    end = data.find(b"\x00", addr)
    if end < 0:
        raise ValueError("no string terminator")
    slot = end - addr
    try:
        enc = ins.encode(en)
    except ins.InsertError as exc:
        raise ValueError(str(exc)) from exc
    if len(enc) > slot:
        raise ValueError(f"needs {len(enc)} bytes, slot is {slot}")
    jp_pages = data[addr:end].count(0x02) + 1
    if enc.count(0x02) != jp_pages - 1:
        raise ValueError(f"has {enc.count(0x02)} page breaks, needs {jp_pages - 1}")
    return enc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_tsv", nargs="+")
    args = ap.parse_args()

    new = {}
    for path in args.out_tsv:
        rows = read_rows(path)
        new.update(rows)

    rejected = []
    valid = {}
    rehomed = 0
    for addr, en in new.items():
        true_addr = real_start(ins.ROM.read_bytes(), addr)
        if true_addr != addr:
            rehomed += 1
        try:
            validate(true_addr, en)
        except ValueError as exc:
            rejected.append((true_addr, en, exc))
            continue
        valid[true_addr] = en
    new = valid
    if rehomed:
        print(f"re-homed {rehomed} address(es) to the true start of their string")

    existing = {}
    order = []
    if TRANSLATIONS.is_file():
        for line in TRANSLATIONS.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.split("\t")
            try:
                addr = int(parts[0], 16)
            except ValueError:
                continue
            existing[addr] = line
            order.append(addr)

    # Addresses in manual.txt are hand repairs and outrank any batch. Skipping them here is what stops a later agent
    # batch from silently reverting a fix, which happened twice (0x84204 the witch's tower, 0x0A1B0B the prologue).
    protected = set()
    manual_path = TRANSLATIONS.parent / "manual.txt"
    if manual_path.is_file():
        for line in manual_path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                protected.add(int(line.split("\t")[0], 16))
            except (ValueError, IndexError):
                continue
    skipped = 0
    for addr in list(new):
        if addr in protected:
            del new[addr]
            skipped += 1
    if skipped:
        print(f"left {skipped} address(es) alone: they are hand repairs in manual.txt")

    replaced = merged = 0
    for addr, en in new.items():
        line = f"{addr:06X}\t{en}"
        if addr in existing:
            if existing[addr] != line:
                existing[addr] = line
                replaced += 1
        else:
            existing[addr] = line
            order.append(addr)
            merged += 1

    header = TRANSLATIONS.read_text(encoding="utf-8").splitlines() if TRANSLATIONS.is_file() else []
    header = [h for h in header if h.lstrip().startswith("#")]
    body = [existing[a] for a in sorted(order)]
    TRANSLATIONS.write_text("\n".join(header + body) + "\n", encoding="utf-8")
    print(f"merged {merged} new, replaced {replaced}; translations.txt now has {len(body)}")
    if rejected:
        print(f"REJECTED {len(rejected)} line(s) that the build would refuse:")
        for addr, en, why in rejected[:20]:
            print(f"  {addr:06X}  {why}\n           {en!r}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
