"""patch_hint.py: use the third-party v009m patch as a LAYOUT hint only (D6).

It diffs the English v009m ROM against the Japan dump and reports what the other translator touched: which banks,
which regions, and what the changed regions look like. That tells us where the text and its pointer tables live
without trusting a single word of its English.

Forbidden uses (D6): copying wording, treating its term choices as binding, deriving `script/` or `tbl/` from it.

    python -X utf8 tools/research/patch_hint.py            # summary
    python -X utf8 tools/research/patch_hint.py --region 0x0B627:0x0B700   # hex + ASCII of one region
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
EN = ROOT.parent / "Tales of Phantasia - Narikiri Dungeon (English v009m).gbc"
BANK = 0x4000


def runs(a, b, gap=4):
    """Contiguous differing byte runs, merged when they are within `gap` bytes."""
    diffs = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
    out = []
    for i in diffs:
        if out and i - out[-1][1] <= gap:
            out[-1][1] = i
        else:
            out.append([i, i])
    return out


def hexdump(data, start, width=16, limit=8):
    lines = []
    for off in range(0, min(len(data), width * limit), width):
        chunk = data[off:off + width]
        hx = " ".join(f"{c:02X}" for c in chunk)
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
        lines.append(f"    {start + off:06X}: {hx:<{width * 3}}  {asc}")
    return "\n".join(lines)


def main():
    if not JP.is_file() or not EN.is_file():
        raise SystemExit("need both the Japan dump (rom/) and the v009m patch (workspace root)")
    jp, en = JP.read_bytes(), EN.read_bytes()
    if len(jp) != len(en):
        raise SystemExit(f"size mismatch: {len(jp)} vs {len(en)}")

    if "--region" in sys.argv:
        lo, hi = sys.argv[sys.argv.index("--region") + 1].split(":")
        lo, hi = int(lo, 0), int(hi, 0)
        print(f"JP {lo:#X}..{hi:#X}")
        print(hexdump(jp[lo:hi], lo, limit=64))
        print(f"EN (v009m) {lo:#X}..{hi:#X}")
        print(hexdump(en[lo:hi], lo, limit=64))
        return

    total = sum(1 for i in range(0, len(jp), BANK))
    print(f"{'bank':>4} {'diff':>6} {'regions':>8}   first region")
    touched = []
    for b in range(min(total, len(jp) // BANK)):
        base = b * BANK
        rs = runs(jp[base:base + BANK], en[base:base + BANK])
        if not rs:
            continue
        n = sum(hi - lo + 1 for lo, hi in rs)
        touched.append((b, n, len(rs)))
        print(f"{b:4d} {n:6d} {len(rs):8d}   {base + rs[0][0]:#07X}..{base + rs[0][1]:#07X}")
    print(f"\nbanks touched: {len(touched)} of {len(jp) // BANK}; "
          f"bytes: {sum(n for _, n, _ in touched)}")
    print("\nRead this as a map of where text lives, nothing more (D6).")


if __name__ == "__main__":
    main()
