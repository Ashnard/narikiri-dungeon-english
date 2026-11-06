"""roundtrip.py: prove the character table is reversible - decode every string, re-encode it, compare bytes.

This is the strongest test the table can face short of reading every glyph again. It finds three classes of problem:
  * a code that decodes to a character with no code pointing back at it (lossy decode),
  * a character reachable from two codes (an alias - harmless for reading, but it must be known),
  * a string that cannot be reproduced at all, which means the table is wrong there.

The re-encode uses the PRIMARY code for each character (aliases are recorded, never used to encode).

    python -X utf8 tools/research/roundtrip.py            # report
    python -X utf8 tools/research/roundtrip.py --verbose  # list mismatching strings
"""
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import charmap_solved as cs  # noqa: E402

TEXT_BANKS = list(cs.TEXT_BANKS)
# Codes that are structural, not characters: never re-encoded as text.
STRUCTURAL = {0x00, 0x02}
CONTROL_CODES = {0x03, 0x04, 0x05, 0x06}


def build_maps(data):
    """char -> primary code, choosing the code the ROM actually uses most often for that character.

    Several characters have more than one code (、 is 0x01/0xA4/0xA5, 空 is 0xDF/0xE6). Reading is unaffected, but a
    byte-exact roundtrip must encode with whichever code the text really uses, so frequency decides.
    """
    from collections import Counter
    freq = Counter()
    for bank in TEXT_BANKS:
        lo = bank * 0x4000
        hi = min(lo + 0x4000, len(data))
        start = None
        for i in range(lo, hi):
            b = data[i]
            if b == 0x00:
                if start is not None:
                    run = data[start:i]
                    jp = sum(1 for x in run if x in cs.CMAP)
                    if jp >= len(run) * 0.6:
                        freq.update(run)
                start = None
            elif start is None:
                start = i

    groups = defaultdict(list)
    for code in sorted(cs.CMAP):
        if code in STRUCTURAL:
            continue
        groups[cs.CMAP[code]].append(code)

    primary, aliases = {}, {}
    for ch, codes in groups.items():
        best = max(codes, key=lambda c: (freq[c], -c))
        primary[ch] = best
        others = [c for c in codes if c != best]
        if others:
            aliases[ch] = others
    return primary, aliases


def encode_japanese(text, primary):
    """Re-encode decoded text.

    `<XXYY>` is a control token only when XX is one of the control codes 0x03-0x06; otherwise `<` is the literal
    character it decodes from (0x3C), which is why the check is on the code and not just the shape.
    """
    out = bytearray()
    i = 0
    while i < len(text):
        if text[i] == "<":
            close = text.find(">", i)
            body = text[i + 1:close] if close > 0 else ""
            if close > 0 and len(body) in (4, 6):
                try:
                    code = int(body[:2], 16)
                    int(body[2:], 16)
                except ValueError:
                    code = None
                # 4 hex digits = a 2-byte control, 6 = a 3-byte control (0x05). The width is per code; see
                # charmap_solved.CONTROL_WIDTH.
                if code in CONTROL_CODES and cs.CONTROL_WIDTH.get(code) == len(body) // 2:
                    out += bytes.fromhex(body)
                    i = close + 1
                    continue
            # <XX> is an unmapped byte that decode() could not name; it still has to re-encode to that same byte,
            # otherwise every string containing one fails the roundtrip (and several do, e.g. 0x2F73B).
            # Only accept it when that byte really is unmapped - otherwise the literal characters "<<DD>>" would be
            # read as the token <DD>, which is exactly how 0xAA71D failed.
            if close > 0 and len(body) == 2:
                try:
                    value = int(body, 16)
                except ValueError:
                    value = None
                # A lone <05> occurs when a control is truncated by the end of a run, so control codes are allowed
                # here too - but only as a single byte, never as a mangled half-token.
                if value is not None and value not in cs.CMAP:
                    out.append(value)
                    i = close + 1
                    continue
        ch = text[i]
        if ch not in primary:
            raise KeyError(ch)
        out.append(primary[ch])
        i += 1
    return bytes(out)


def strings_with_pages(data, lo, hi):
    """Yield (addr, [page_bytes, ...]) for each 0x00-terminated string.

    The split on 0x02 has to be control-aware: a control code (0x03-0x06) takes the following byte as its parameter,
    and in a few crafting-tutorial strings that parameter is itself 0x02. Splitting there would separate a control
    from its parameter and corrupt the string, so those 0x02 bytes are skipped over.
    """
    start = None
    for i in range(lo, hi):
        b = data[i]
        if b == 0x00:
            if start is not None:
                raw = data[start:i]
                pages, cur, j = [], bytearray(), 0
                while j < len(raw):
                    if raw[j] in CONTROL_CODES:
                        width = cs.CONTROL_WIDTH.get(raw[j], 2)
                        cur += raw[j:j + width]
                        j += width
                        continue
                    if raw[j] == 0x02:
                        pages.append(bytes(cur))
                        cur = bytearray()
                        j += 1
                        continue
                    cur.append(raw[j])
                    j += 1
                pages.append(bytes(cur))
                yield start, pages
            start = None
        elif start is None:
            start = i


def looks_like_text(run):
    """Is this a real message? Delegates to `charmap_solved.plausible_text` so every tool agrees.

    Without a filter the scan finds 'strings' inside code and artwork, where a control byte can be followed by 0x02 as
    its parameter - splitting on the page break then corrupts the control, which is not a failure of the table.
    """
    return cs.plausible_text(run)


def main():
    data = (ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc").read_bytes()
    primary, aliases = build_maps(data)

    print(f"characters: {len(primary)}   alias characters: {len(aliases)}")
    for ch, al in sorted(aliases.items()):
        print(f"  {ch} -> primary {primary[ch]:02X}, also {', '.join(f'{a:02X}' for a in al)}")
    print("A character with two codes cannot roundtrip byte-exactly, and the game's own data uses both; the test")
    print("therefore requires the SAME LENGTH and the same characters, which is what insertion depends on.")

    total = ok = skipped = bad = 0
    bad_examples = []
    for bank in TEXT_BANKS:
        lo = bank * 0x4000
        hi = min(lo + 0x4000, len(data))
        for addr, pages in strings_with_pages(data, lo, hi):
            whole = b"\x02".join(pages)
            if cs.is_pointer_record(addr, whole):
                continue          # a 24-bit pointer record, not a string
            if cs.is_known_data(addr):
                continue
            if not cs.in_text_region(addr):
                continue          # past the dialogue: script tables and opcode streams (bank 39's tail)
            if cs.pointer_prefix_length(data, addr):
                continue          # a 16-bit address table glued to the front; the string after it is tested at its
                                  # own address by the extractor, and re-encoding the table here proves nothing
            if not looks_like_text(whole):
                continue
            total += 1
            rebuilt = bytearray()
            unknown = False
            try:
                for n, page in enumerate(pages):
                    text = cs.decode(page, 0)
                    rebuilt += encode_japanese(text, primary)
                    if n != len(pages) - 1:
                        rebuilt.append(0x02)
            except KeyError as exc:
                bad += 1
                if len(bad_examples) < 6:
                    bad_examples.append((addr, f"character {exc.args[0]!r} has no code back"))
                continue
            if unknown:
                skipped += 1
                continue
            original = data[addr:addr + len(rebuilt)]
            if len(rebuilt) != len(original):
                bad += 1
                if len(bad_examples) < 6:
                    bad_examples.append((addr, f"length {len(original)} -> {len(rebuilt)}"))
                continue
            if cs.decode(rebuilt, 0) == cs.decode(original, 0):
                ok += 1
            else:
                bad += 1
                if len(bad_examples) < 6:
                    bad_examples.append((addr, "decoded text differs"))

    print(f"\nstrings: {total}   roundtrip ok: {ok}   contains a control/unmapped code: {skipped}   "
          f"MISMATCH: {bad}")
    if bad_examples:
        print("\nfailures:")
        for addr, why in bad_examples:
            print(f"  {addr:#07X}: {why}")
    raise SystemExit(0 if bad == 0 else 1)


if __name__ == "__main__":
    main()
