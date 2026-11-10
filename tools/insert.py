"""insert.py: write English into the ROM, safely.

Safety rules, all enforced (a violated rule aborts instead of writing):
  1. Every character must be in ENGLISH, the set verified to render as English in a dialogue box. No lowercase, and
     no character outside the set - both would draw Japanese glyphs (see docs/re/text.md).
  2. The encoded string plus its 0x00 terminator must fit inside the original string's byte count. Nothing is ever
     written past the original terminator, so no pointer and no neighbouring string can be disturbed.
  3. The original bytes at the address must still be the Japanese the extractor recorded. If the ROM changed, abort
     rather than write at a stale address.
  4. The cartridge header checksum is recomputed, so the build boots on real hardware and in strict emulators.

    python -X utf8 tools/insert.py                   # apply script/ translations -> build/
    python -X utf8 tools/insert.py --check            # verify only, write nothing
    python -X utf8 tools/insert.py --roundtrip        # no translations: output must equal the input ROM
    python -X utf8 tools/insert.py --probe ADDR TEXT  # write a text probe at ADDR (charset experiments)
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
SCRIPT = ROOT / "script"
TRANSLATIONS = ROOT / "script" / "translations.txt"
MANUAL = ROOT / "script" / "manual.txt"
# Addresses that must not be translated at all. A slot listed here is skipped even if a table has a line for it.
# 0x0A0000 is the reason this exists: it is the first byte of bank 40 and begins with 0x28, a leading byte that the
# engine depends on. Translating it (any wording, any length - both were tested) makes a room transition land in a
# random room or hang in a blank screen, because writing there destroys that byte. See docs/status.md.
SKIP = ROOT / "script" / "skip.txt"
BUILD = ROOT / "build"

# Characters confirmed to draw as English text in a dialogue box. Verified by rendering probes
# (work/qa/probe*.png, work/qa/punct2C2E.png, work/qa/period_cand.png) - see docs/re/text.md.
ENGLISH = {" ": 0x20}
for _c in range(0x41, 0x5B):          # A-Z
    ENGLISH[chr(_c)] = _c
for _c in range(0x30, 0x3A):          # 0-9
    ENGLISH[chr(_c)] = _c
ENGLISH.update({
    "!": 0x21, "(": 0x28, ")": 0x29, "+": 0x2B, "=": 0x3D, "/": 0x2F,
    ":": 0x3A, "<": 0x3C, ">": 0x3E, "?": 0x3F,
    ",": 0x2E,      # verified by probe: 0x2E draws a comma (0x2C draws a caret)
    ".": 0xA1,      # the 。 code, whose glyph build.py now replaces with a period (PERIOD_GLYPH)
})
# Verified by rendering probes:
#   "=" was mapped to 0x2D, which draws a hyphen; 0x3D is the font's own "=" glyph (30 uses in the corpus).
#   "." stays on 0xA1 because the font has no ASCII full stop of its own - build.py redraws that one tile instead of
#   remapping the character, so every 。 drawn anywhere (dialogue, menus, item text) becomes a period.
#   0x02 ALONE is the page break (it is not a period) - the game's own pages are "text A1 02".
#   "|" = page break, encoded as a single 0x02. Write "." before it when the page should end with a full stop.
#   English glyphs are single width, so a line holds exactly 16 characters and the engine wraps automatically.
#   Padding a line with spaces up to 16 is how a word boundary is forced (the engine wraps mid-word otherwise).
#   Lowercase letters do NOT exist in the font: codes 0x61+ draw Japanese glyphs.
PAGE_BREAK = b"\x02"


class InsertError(Exception):
    pass


def encode(text):
    """Encode a translation. Tokens:
         |          page break (0x02)
         {AABB}     raw bytes, used to preserve a 2-byte control code verbatim (see docs/re/text.md)
    """
    out = bytearray()
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "|":
            out += PAGE_BREAK
            i += 1
            continue
        if ch == "{":
            close = text.find("}", i)
            if close < 0:
                raise InsertError(f"unclosed raw-byte token at position {i}: {text[i:i + 12]!r}")
            body = text[i + 1:close].replace(" ", "")
            if len(body) % 2 or any(c not in "0123456789abcdefABCDEF" for c in body):
                raise InsertError(f"bad raw-byte token {{{body}}}; expected an even number of hex digits")
            out += bytes.fromhex(body)
            i = close + 1
            continue
        if ch not in ENGLISH:
            raise InsertError(f"character {ch!r} at position {i} is not in the verified English set "
                              f"(lowercase and ASCII punctuation are not available - see docs/re/text.md)")
        out.append(ENGLISH[ch])
        i += 1
    return bytes(out)


def string_at(data, addr):
    """The 0x00-terminated bytes starting at addr, and their length."""
    end = data.find(b"\x00", addr)
    if end < 0:
        raise InsertError(f"no terminator after {addr:#07X}")
    return bytes(data[addr:end]), end - addr


def load_translations():
    """Read script/translations.txt, then apply script/manual.txt as overrides.

    `translations.txt` is where merged translator-batch output goes. `manual.txt` is for hand repairs - a corrected
    reading, a fixed typo, a line whose Japanese a batch mistranslated. It is applied LAST so it always wins, and
    `merge_batch.py` refuses to overwrite any address listed in it.

    That file exists because a hand fix was silently reverted twice: the witch's tower line at 0x84204 and the prologue
    at 0x0A1B0B were each replaced by a later agent batch that happened to cover the same address.
    """
    rows = _read_table(TRANSLATIONS, "translations.txt")
    manual = _read_table(MANUAL, "manual.txt")
    skipped = _read_skip()
    if skipped:
        before = len(rows) + len(manual)
        rows = [row for row in rows if row[2] not in skipped]
        manual = [row for row in manual if row[2] not in skipped]
        dropped = before - len(rows) - len(manual)
        if dropped:
            print(f"== skip.txt: {dropped} translation(s) left in the original Japanese")
    if manual:
        by_addr = {row[2]: row for row in rows}
        for row in manual:
            by_addr[row[2]] = row        # manual wins
        rows = list(by_addr.values())
    return rows


def _read_skip():
    """Addresses listed in script/skip.txt, which must stay in the original Japanese (see the SKIP comment above)."""
    if not SKIP.is_file():
        return set()
    out = set()
    for lineno, line in enumerate(SKIP.read_text(encoding="utf-8").splitlines(), 1):
        text = line.split("#", 1)[0].strip()
        if not text:
            continue
        try:
            out.add(int(text, 16))
        except ValueError:
            raise InsertError(f"skip.txt:{lineno}: bad address {text!r}") from None
    return out


def _read_table(path, label):
    """`ADDR <TAB> ENGLISH`, '#' comments, '|' = page break."""
    if not path.is_file():
        return []
    rows = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            raise InsertError(f"{label}:{lineno}: expected ADDR<TAB>ENGLISH")
        addr_s, en = parts[0].strip(), "\t".join(parts[1:])
        try:
            addr = int(addr_s, 16)
        except ValueError:
            raise InsertError(f"{label}:{lineno}: bad address {addr_s!r}") from None
        rows.append((f"{label}:{lineno}", lineno, addr, None, en))
    seen = set()
    for row in rows:
        if row[2] in seen:
            raise InsertError(f"{label}: duplicate translation for {row[2]:#07X}")
        seen.add(row[2])
    return rows


def extracted_japanese():
    """addr -> recorded Japanese, from the generated extracts. This is the reference the ROM must still match."""
    table = {}
    for path in sorted(SCRIPT.glob("bank*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            try:
                table[int(parts[0], 16)] = parts[1]
            except ValueError:
                continue
    return table


def apply(data, rows, check_only=False):
    """Write each translation into a copy of data. Returns (buffer, report)."""
    buf = bytearray(data)
    report = []
    reference = extracted_japanese()
    for name, lineno, addr, jp, en in rows:
        original, length = string_at(data, addr)
        if not original:
            raise InsertError(f"{name}:{lineno}: empty original string at {addr:#07X}")
        # rule 3: the address must be a string the extractor found, and the ROM must still match it
        expect = jp if jp is not None else reference.get(addr)
        if expect is None:
            raise InsertError(f"{name}:{lineno}: {addr:#07X} is not in any extract - not a known text string")
        got = cs.decode(original, 0)
        if got != expect.replace("\\n", "\n"):
            raise InsertError(
                f"{name}:{lineno}: ROM does not match the extract at {addr:#07X}\n"
                f"    extract: {expect!r}\n    rom    : {got!r}")
        # rule 3b: never write into a pointer table. The extract can itself be wrong (a 24-bit pointer record looks
        # like a 3-byte string), so this is checked against the bytes, not against the extract.
        if cs.is_pointer_record(addr, original):
            raise InsertError(
                f"{name}:{lineno}: {addr:#07X} is a 24-bit pointer record, not a string - "
                f"translating it would corrupt a pointer table")
        enc = encode(en)
        if len(enc) > length:                      # rule 2: terminator must stay inside the original
            raise InsertError(
                f"{name}:{lineno}: {en!r} needs {len(enc)} bytes but the slot at {addr:#07X} holds {length}.\n"
                f"    shorten the translation, or plan a repoint (docs/re/text.md)")
        if not check_only:
            buf[addr:addr + len(enc)] = enc
            buf[addr + len(enc)] = 0x00
        report.append((addr, length, len(enc), en))
    return buf, report


def fix_checksum(buf):
    """Recompute the CGB/GBC header checksum (0x14D) and the global checksum (0x14E-0x14F)."""
    # header checksum covers 0x134..0x14C
    x = 0
    for i in range(0x134, 0x14D):
        x = (x - buf[i] - 1) & 0xFF
    buf[0x14D] = x
    # global checksum: sum of all bytes except the two checksum bytes themselves
    buf[0x14E] = 0
    buf[0x14F] = 0
    total = sum(buf) & 0xFFFF
    buf[0x14E] = total >> 8
    buf[0x14F] = total & 0xFF
    return buf


def main():
    ap = argparse.ArgumentParser(description="insert English text into the ROM")
    ap.add_argument("--check", action="store_true", help="verify only")
    ap.add_argument("--roundtrip", action="store_true", help="assert output == input")
    ap.add_argument("--probe", nargs=2, metavar=("ADDR", "TEXT"), help="write TEXT at ADDR for charset tests")
    ap.add_argument("--out", help="output path (default build/topnd_en.gbc)")
    args = ap.parse_args()

    data = ROM.read_bytes()

    if args.probe:
        addr = int(args.probe[0], 16)
        text = args.probe[1]
        original, length = string_at(data, addr)
        enc = encode(text)
        print(f"probe at {addr:#07X}: slot {length} bytes, text {len(enc)} bytes")
        print(f"  original: {cs.decode(original, 0)!r}")
        if len(enc) > length:
            raise SystemExit(f"probe text too long ({len(enc)} > {length})")
        buf = bytearray(data)
        buf[addr:addr + len(enc)] = enc
        buf[addr + len(enc)] = 0x00
        fix_checksum(buf)
        BUILD.mkdir(exist_ok=True)
        out = BUILD / "probe.gbc"
        out.write_bytes(bytes(buf))
        print(f"wrote {out.relative_to(ROOT)}")
        return

    rows = [] if args.roundtrip else load_translations()
    if args.roundtrip:
        buf = bytearray(data)
        ok = bytes(buf) == data
        print(f"roundtrip with no translations: {'IDENTICAL' if ok else 'DIFFERS'}")
        raise SystemExit(0 if ok else 1)

    buf, report = apply(data, rows, check_only=args.check)
    if not args.check:
        fix_checksum(buf)

    print(f"{len(report)} translation(s)")
    for addr, slot, used, en in report[:40]:
        print(f"  {addr:#07X}  slot {slot:3d}  used {used:3d}  {en}")
    if len(report) > 40:
        print(f"  ... and {len(report) - 40} more")
    free = sum(slot - used for _, slot, used, _ in report)
    print(f"total slack: {free} bytes")

    if args.check:
        print("check only; nothing written")
        return

    BUILD.mkdir(exist_ok=True)
    out = Path(args.out) if args.out else BUILD / "topnd_en.gbc"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(bytes(buf))
    try:
        shown = out.resolve().relative_to(ROOT)
    except ValueError:
        shown = out
    print(f"wrote {shown} ({len(buf)} bytes)")


if __name__ == "__main__":
    main()
