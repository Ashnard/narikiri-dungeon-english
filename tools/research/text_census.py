"""text_census.py: inventory every text-drawing structure in a ROM, and report which ones are still Japanese.

Why this exists. The build pipeline models exactly **one** text system: 0x00-terminated character-code strings inside
`charmap_solved.TEXT_REGIONS`, drawn by the dialogue engine. Everything else on screen is drawn from *tile-index runs* -
a count byte followed by VRAM tile numbers - addressed by a 2-byte immediate in code, by a display-list record, or by a
pointer table. `extract.py`/`insert.py` cannot see those, so every one of them has been found by a play-tester's
screenshot and then reverse-engineered by hand, one beta at a time (personality labels, skill-popup help, encyclopedia
rows, battle-result titles...). This tool finds them mechanically instead, so "what is still Japanese" is a measurement
rather than a search.

A glyph list is located the way `docs/re/menu.md` locates it: the uploader is the far call `CALL 0x04F7 / 59 09 04`
(= 0x0959 in bank 4), and the address it uploads is the `LD HL,<list>` immediate in front of it. The list starts with
`<x> 01 <y>`, which sets the base VRAM tile of slot 0 (`base = prefix[0] + prefix[2]`, measured for every list); the
codes after it are the glyphs. A run is `[count][tile]...` where `tile = base + slot`.

Two rules keep the report honest:

* **a run must be addressed** - a code immediate `LD HL,<run>`, a display-list `01 <dst16> <src16>` record, or a table
  of >= 2 consecutive window pointers. Data that merely looks like tiles is dropped;
* **a run is attributed to the list with the tightest base that still covers all its tiles** - a screen picks its base
  to sit right under its own tiles, so the largest base below the run's lowest tile is the owner. Without this, the
  encyclopedia's kana runs are also claimed by the items list (whose window overlaps) and the census reports the
  translated items page as 117 untranslated runs.

A run that still decodes as kana is Japanese that no tool claims. Each one wants either a translation row in
`script/menu.py`, or - when its English does not fit the slot - relocation of the run plus a re-point of the site this
tool prints.

    python -X utf8 tools/research/text_census.py                  # the build: what still shows Japanese
    python -X utf8 tools/research/text_census.py --rom japan       # the dump: the full scope
    python -X utf8 tools/research/text_census.py --lists           # the glyph lists only
    python -X utf8 tools/research/text_census.py --runs            # every referenced run
    python -X utf8 tools/research/text_census.py --jp-only         # only the runs that still decode as kana
    python -X utf8 tools/research/text_census.py --bank 11         # restrict the run scan to one bank

Exit code is 1 when a Japanese run is found, so this can become a guard once the known ones are cleared.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

JAPAN = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

# `CALL 0x04F7` followed by the inline far-call operand `59 09 04` = "run 0x0959 in bank 4", the glyph uploader.
UPLOAD_SEAM = bytes([0xCD, 0xF7, 0x04, 0x59, 0x09, 0x04])
OP_LD_HL = 0x21
OP_LIST_RECORD = 0x01
SCREEN_BUF = 0xD243          # 32 tiles wide; row, col = divmod(dst - SCREEN_BUF, 0x20)
BUF_ROWS = 18
MAX_RUN = 0x40
RUN_BANK = 4                 # menu runs live in bank 4 next to their lists (docs/re/menu.md)


def to_file(bank, addr):
    """Window address in `bank` -> file offset."""
    if bank == 0:
        return addr if addr < 0x4000 else None
    if 0x4000 <= addr < 0x8000:
        return bank * 0x4000 + (addr - 0x4000)
    return None


def to_window(offset):
    """File offset -> (bank, window address 0x4000..0x7FFF)."""
    bank, rem = divmod(offset, 0x4000)
    return bank, 0x4000 + rem


def is_japanese(ch):
    o = ord(ch)
    return (0x3000 <= o <= 0x30FF) or (0x4E00 <= o <= 0x9FFF) or (0xFF00 <= o <= 0xFFEF)


def is_ascii_letter(ch):
    return ch.isascii() and (ch.isalnum() or ch in " .,!?()[]<>+-/':")


class GlyphList:
    """One glyph list: where it is, the base VRAM tile of slot 0, and the codes it holds."""

    __slots__ = ("offset", "site", "prefix", "base", "codes")

    def __init__(self, offset, site, prefix, codes):
        self.offset = offset
        self.site = site          # where the upload happens (the `CALL 0x04F7` seam)
        self.prefix = bytes(prefix)
        self.codes = list(codes)  # glyph codes only - the 3-byte prefix is stripped
        self.base = (prefix[0] + prefix[2]) & 0xFF

    @property
    def slots(self):
        return len(self.codes)

    @property
    def top(self):
        return self.base + len(self.codes)

    def covers(self, tiles):
        return all(tile == 0x00 or self.base <= tile < self.top for tile in tiles)

    def glyph(self, tile):
        """Tile number -> character, or None when the tile is outside this list's window."""
        slot = tile - self.base
        if 0 <= slot < len(self.codes):
            return cs.CMAP.get(self.codes[slot])
        return None

    def label(self):
        shown = "".join(cs.CMAP.get(c, ".") for c in self.codes[:26])
        return f"{self.offset:#07X} base {self.base:#04X} slots {self.slots:3d}  {shown!r}"


def find_glyph_lists(data, verbose=False):
    """Every `LD HL,<list>` + uploader far-call pair in the ROM.

    The list is in the bank named by the far call's own operand (`59 09 04` = code 0x0959 in bank 4), **not** in the
    caller's bank: the per-screen bytecode lives in banks 5, 8, 9, 10, 11, 13 and 14 and still uploads a bank-4 list.
    Reading the caller's bank instead is what found only the three screens whose code happens to sit in bank 4.
    """
    out, seen = [], set()
    pos = 0
    while True:
        seam = data.find(UPLOAD_SEAM, pos)
        if seam < 0:
            break
        pos = seam + 1
        list_bank = data[seam + 5]          # the far-call operand's bank byte
        list_file = None
        for back in range(3, 16):
            j = seam - back
            if j < 0 or data[j] != OP_LD_HL:
                continue
            addr = data[j + 1] | (data[j + 2] << 8)
            cand = to_file(list_bank, addr)
            if cand is not None and 0 <= cand < len(data) - 4:
                list_file = cand
                break
        if list_file is None:
            if verbose:
                print(f"  upload at {seam:#08X} has no LD HL in front - skipped")
            continue
        if list_file in seen:
            continue
        prefix = bytes(data[list_file:list_file + 3])
        if prefix[1] != 0x01:
            # A list always starts `<x> 01 <y>`; anything else means the immediate was not a glyph list.
            if verbose:
                print(f"  upload at {seam:#08X} -> {list_file:#07X} has prefix {prefix.hex(' ')}, not a list")
            continue
        end = data.find(b"\x00", list_file)
        if end < 0 or not (4 <= end - list_file <= 0x200):
            continue
        codes = list(data[list_file + 3:end])   # the prefix is data, not glyphs
        if not any(codes):
            continue                            # free space that has not been written yet
        seen.add(list_file)
        out.append(GlyphList(list_file, seam, prefix, codes))
    return out


def in_recorded_text(addr):
    """True only when `addr` is inside a *recorded* text range.

    Deliberately not `charmap_solved.in_text_region`: that returns True for a bank with **no** recorded bounds, because
    the extractor must err towards looking at text. Here the question is the opposite ("is this a dialogue string I
    should leave alone?"), and bank 4 - where every menu run lives - has no recorded bounds at all.
    """
    for bank, ranges in cs.TEXT_REGIONS.items():
        if bank * 0x4000 <= addr < (bank + 1) * 0x4000:
            return any(lo <= addr <= hi for lo, hi in ranges)
    return False


def build_pair_index(data):
    """Map every 2-byte little-endian value that could be a window address to the offsets it occurs at.

    Only 0x4000..0x7FFF values are indexed: those are the only ones that can address a run, and leaving the other three
    quarters out holds the index to a few hundred thousand entries on a 2 MB ROM.
    """
    index = {}
    for i in range(len(data) - 1):
        value = data[i] | (data[i + 1] << 8)
        if 0x4000 <= value < 0x8000:
            index.setdefault(value, []).append(i)
    return index


def run_span(data, offset):
    """Read `[count][tile]...` at `offset`. Returns (count, tiles) or None."""
    if not (0 <= offset < len(data) - 1):
        return None
    count = data[offset]
    if not 1 <= count <= MAX_RUN:
        return None
    tiles = data[offset + 1:offset + 1 + count]
    if len(tiles) != count:
        return None
    return count, tiles


def references(index, data, target_file):
    """Every place that addresses `target_file` as a window value.

    Returns [(site_offset, kind)] with kind 'code' (an `LD HL,<run>` immediate), 'list' (a display-list src) or 'table'
    (a bare pointer in a run of >= 2 consecutive ones).
    """
    hits = []
    _, addr = to_window(target_file)
    for i in index.get(addr, ()):
        if i >= 1 and data[i - 1] == OP_LD_HL:
            hits.append((i, "code"))
            continue
        if i >= 3 and data[i - 3] == OP_LIST_RECORD:
            dst = data[i - 2] | (data[i - 1] << 8)
            if SCREEN_BUF <= dst < SCREEN_BUF + 0x20 * BUF_ROWS:
                hits.append((i, "list"))
                continue
        prev = data[i - 2] | (data[i - 1] << 8) if i >= 2 else None
        nxt = data[i + 2] | (data[i + 3] << 8) if i + 3 < len(data) else None
        for neigh in (prev, nxt):
            if neigh is None or not (0x4000 <= neigh < 0x8000):
                continue
            nf = to_file(to_window(target_file)[0], neigh)
            if nf is not None and 0 <= nf < len(data) and 1 <= data[nf] <= MAX_RUN:
                hits.append((i, "table"))
                break
    return hits


def classify_run(lst, tiles):
    """Decode a run through one glyph list. Returns (text, jp, ascii, unknown) counts."""
    chars, jp, asc, unk = [], 0, 0, 0
    for tile in tiles:
        if tile == 0x00:
            # 0x00 inside a run is an engine-filled placeholder (the skill rows' icons); it draws no glyph.
            chars.append("\u00b7")
            continue
        ch = lst.glyph(tile)
        if ch is None:
            chars.append(f"<{tile:02X}>")
            unk += 1
            continue
        chars.append(ch)
        if is_japanese(ch):
            jp += 1
        elif is_ascii_letter(ch):
            asc += 1
    return "".join(chars), jp, asc, unk


def owner_of(tiles, lists):
    """The list a run belongs to: the tightest base that still covers every tile (ties: fewest slots)."""
    eligible = [lst for lst in lists if lst.covers(tiles)]
    if not eligible:
        return None
    return max(eligible, key=lambda lst: (lst.base, -lst.slots))


# Ground truth for the self-test: the items page's eight category runs, which beta18/beta19 shipped in English. If the
# detector, the attribution or the decoder regress, these stop reading as words - which is how the 3-byte prefix bug in
# this tool was caught (every label came out three slots late).
ITEMS_TRUTH = {
    0x11989: "NONE", 0x11992: "SUIT", 0x11999: "BDG", 0x1199D: "ACCESS",
    0x119A4: "MED", 0x119A8: "GOODS", 0x119B1: "MEAL", 0x119B6: "ITM",
}


def selftest(data):
    """Assert that the census reproduces known-translated runs. Returns a list of failure strings."""
    lists, rows = census(data, banks={RUN_BANK})
    by_offset = {}
    for r in rows:
        by_offset.setdefault(r["offset"], []).append(r)
    failures = []
    if len(lists) < 10:
        failures.append(f"only {len(lists)} glyph lists found; the ROM has at least the 10 screens menu_patch knows")
    for offset, want in ITEMS_TRUTH.items():
        got = [r for r in by_offset.get(offset, ()) if not r["jp"]]
        if not got:
            failures.append(f"items run {offset:#07X} should decode as English {want!r}, found "
                            f"{[r['text'] for r in by_offset.get(offset, ())] or 'nothing'}")
            continue
        best = max(got, key=lambda r: r["ascii"])
        if best["text"].strip() != want:
            failures.append(f"items run {offset:#07X} decodes {best['text']!r}, expected {want!r}")
    return failures


def census(data, banks=None, verbose=False):
    """Return (lists, rows). A row is one referenced run, decoded through its attributed list."""
    lists = find_glyph_lists(data, verbose=verbose)
    index = build_pair_index(data)
    if banks is None:
        # Default to bank 4 only: that is where every menu screen's runs live, and it is the one bank where the
        # attribution below was validated against shipped translations (the items page's runs come back as
        # NONE/SUIT/BDG/ACCESS/MED/GOODS/MEAL/ITM). Scanning every bank turns up single bytes that coincide with
        # `LD HL,imm` immediates in ordinary data, so it reports hundreds of "runs" that are not text at all.
        banks = {RUN_BANK}
    rows = []
    for bank in sorted(banks):
        lo = bank * 0x4000
        hi = min(lo + 0x4000, len(data))
        for t in range(lo, hi - 2):
            span = run_span(data, t)
            if span is None:
                continue
            count, tiles = span
            if in_recorded_text(t):
                continue        # a dialogue string in a text bank, not a tile run
            if cs.is_known_data(t):
                continue        # proven table/tail data (charmap_solved.BAD_STRINGS)
            lst = owner_of(tiles, lists)
            if lst is None:
                continue
            if not any(tile and lst.glyph(tile) for tile in tiles):
                continue
            refs = references(index, data, t)
            if not refs:
                continue
            # A bare pointer-table hit is weaker evidence than a code immediate, so it only counts for a multi-tile
            # run - a single table byte can otherwise masquerade as a glyph (bank 9's item-name table does exactly
            # that when the scan is widened past bank 4).
            if not any(kind in ("code", "list") for _, kind in refs) and count < 2:
                continue
            text, jp, asc, unk = classify_run(lst, tiles)
            rows.append({
                "list": lst, "offset": t, "bank": bank, "count": count, "text": text,
                "jp": jp, "ascii": asc, "unknown": unk, "refs": refs,
            })
    return lists, rows


def main():
    ap = argparse.ArgumentParser(description="inventory the ROM's text-drawing structures")
    ap.add_argument("--rom", default="build", help="'build', 'japan', or a path to a .gbc")
    ap.add_argument("--bank", type=int, action="append", help="restrict the run scan to this bank (repeatable)")
    ap.add_argument("--lists", action="store_true", help="print the glyph lists only")
    ap.add_argument("--runs", action="store_true", help="print every referenced run")
    ap.add_argument("--jp-only", action="store_true", help="print only runs that still decode as Japanese")
    ap.add_argument("--selftest", action="store_true", help="check the census reproduces known-translated runs")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    if args.rom == "build":
        rom = BUILD
    elif args.rom == "japan":
        rom = JAPAN
    else:
        rom = Path(args.rom)
    data = rom.read_bytes()
    print(f"rom: {rom}")

    if args.selftest:
        if rom != BUILD:
            print("selftest is defined for the build only: it asserts that the shipped English runs decode as words")
            return 0
        failures = selftest(data)
        for f in failures:
            print(f"FAIL {f}")
        print("selftest passed" if not failures else f"{len(failures)} selftest failure(s)")
        return 1 if failures else 0

    lists, rows = census(data, banks=args.bank, verbose=args.verbose)
    print(f"glyph lists found by the uploader seam: {len(lists)}")
    for lst in sorted(lists, key=lambda l: l.offset):
        mine = [r for r in rows if r["list"] is lst]
        jp = [r for r in mine if r["jp"]]
        print(f"  {lst.label()}  runs {len(mine):3d}  kana {len(jp):3d}")
    if args.lists:
        return 0

    shown = rows
    if args.jp_only:
        shown = [r for r in rows if r["jp"]]
    elif args.runs:
        shown = rows
    else:
        shown = []
    if shown:
        print()
        for r in sorted(shown, key=lambda r: (r["offset"], r["list"].offset)):
            kinds = ",".join(sorted({k for _, k in r["refs"]}))
            sites = " ".join(f"{s:#07X}" for s, _ in r["refs"][:3])
            print(f"  run {r['offset']:#07X} b{r['bank']:<3d} n={r['count']:2d} base {r['list'].base:#04X} "
                  f"refs[{kinds} {sites}] jp{r['jp']:2d} en{r['ascii']:2d} unk{r['unknown']:2d}  {r['text']!r}")

    jp_rows = [r for r in rows if r["jp"]]
    # One stray kana byte is usually a coincidental tile in an otherwise-English run ("3。O3"). Two or more in a row is
    # what a Japanese word looks like, so those are the rows worth acting on.
    coherent = [r for r in jp_rows if r["jp"] >= 2]
    print(f"\nreferenced runs: {len(rows)}   with any kana: {len(jp_rows)}   still reading as Japanese: {len(coherent)}")
    if not jp_rows:
        print("every referenced run decodes to English")
        return 0
    print("each of these is either a translation row missing from script/menu.py, or a structure no tool owns yet;")
    print("the site addresses are the immediates to re-point if the English needs a relocated run:")
    for r in sorted(coherent or jp_rows, key=lambda r: (-r["jp"], r["offset"])):
        kinds = ",".join(sorted({k for _, k in r["refs"]}))
        print(f"  {r['offset']:#07X} b{r['bank']:<3d} n={r['count']:2d} list {r['list'].offset:#07X} "
              f"base {r['list'].base:#04X} refs[{kinds}]  {r['text']!r}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
