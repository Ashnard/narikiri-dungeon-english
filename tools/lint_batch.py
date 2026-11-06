"""lint_batch.py: validate a translator's output before it is merged. Prints OK or a per-line reason.

Checks, per line of a `<batch>.out.tsv` (`ADDR <TAB> ENGLISH`):
  1. the address exists in the batch,
  2. every character is in the verified English set (no lowercase, no ASCII punctuation that the font lacks),
  3. any `{XXYY}` control token preserved from the Japanese is still a valid control pair,
  4. the page count matches (`|` count == PAGES - 1),
  5. the encoded bytes fit the slot,
  6. the result is non-empty.

It reuses the inserter's own encoder, so a line that passes here will pass the build.

    python -X utf8 tools/lint_batch.py work/tl/bank039.out.tsv
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402


def load_batch(path):
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("ADDR"):
            continue
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        rows[int(parts[0], 16)] = {"slot": int(parts[1]), "pages": int(parts[2]), "jp": parts[3]}
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_tsv")
    ap.add_argument("--batch", help="the .tsv the output belongs to (default: replace .out.tsv)")
    args = ap.parse_args()

    out_path = Path(args.out_tsv)
    batch_path = Path(args.batch) if args.batch else Path(str(out_path).replace(".out.tsv", ".tsv"))
    if not batch_path.is_file():
        raise SystemExit(f"missing batch file {batch_path}")
    batch = load_batch(batch_path)

    errors, warnings, ok = [], [], 0
    seen = set()
    for lineno, line in enumerate(out_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("ADDR"):
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            errors.append(f"{lineno}: expected ADDR<TAB>ENGLISH")
            continue
        try:
            addr = int(parts[0], 16)
        except ValueError:
            errors.append(f"{lineno}: bad address {parts[0]!r}")
            continue
        en = "\t".join(parts[1:])
        if addr in seen:
            errors.append(f"{lineno}: {addr:#07X} listed twice")
            continue
        seen.add(addr)
        if addr not in batch:
            errors.append(f"{lineno}: {addr:#07X} is not in this batch")
            continue
        info = batch[addr]
        if not en.strip():
            errors.append(f"{lineno}: {addr:#07X} empty translation")
            continue
        try:
            enc = ins.encode(en)
        except ins.InsertError as exc:
            errors.append(f"{lineno}: {addr:#07X} {exc}")
            continue
        # Count PIPES in the source, not 0x02 bytes in the encoding: a control token can contain a literal 0x02
        # ({05D902}), so byte-counting made a 12-page string look like it needed 11 pipes when it needs 10.
        if en.count("|") != info["pages"] - 1:
            errors.append(f"{lineno}: {addr:#07X} has {en.count('|')} page breaks, "
                          f"needs {info['pages'] - 1}")
            continue
        if len(enc) > info["slot"]:
            errors.append(f"{lineno}: {addr:#07X} needs {len(enc)} bytes, slot is {info['slot']}")
            continue
        # a control token in the Japanese must survive into the English
        for token in _tokens(info["jp"]):
            if f"{{{token}}}" not in en.upper():
                warnings.append(f"{lineno}: {addr:#07X} Japanese has <{token}> but the translation "
                                f"does not carry {{{token}}}")
        ok += 1

    missing = set(batch) - seen
    print(f"{out_path.name}: {ok} ok, {len(errors)} errors, {len(warnings)} warnings, "
          f"{len(missing)} strings left untranslated")
    for e in errors[:40]:
        print("  ERROR", e)
    for w in warnings[:20]:
        print("  warn ", w)
    if errors:
        raise SystemExit(1)
    print("OK")


def page_breaks(data, addr):
    """Kept for reference; page counts now come from the batch, which computes them control-aware."""
    end = data.find(b"\x00", addr)
    if end < 0:
        return 0
    n = 0
    i = addr
    while i < end:
        b = data[i]
        if b in cs.CONTROL_WIDTH:
            i += cs.CONTROL_WIDTH[b]
            continue
        if b == 0x02:
            n += 1
        i += 1
    return n


def _tokens(jp):
    """Control tokens in the Japanese, e.g. <04DB> (2-byte) or <05E8FD> (3-byte).

    The width is per code - 0x05 takes two parameters - so both lengths are accepted and the translation must carry
    the token unchanged. Emitting a 3-byte control as 2 bytes makes the game eat the following character.
    """
    out, i = [], jp.find("<")
    while i >= 0:
        close = jp.find(">", i)
        if close < 0:
            break
        body = jp[i + 1:close]
        if len(body) in (4, 6) and body[:2].upper() in {"03", "04", "05", "06"}:
            out.append(body.upper())
        i = jp.find("<", close)
    return out


if __name__ == "__main__":
    main()
