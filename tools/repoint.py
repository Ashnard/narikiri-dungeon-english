"""repoint.py: one validated engine for every in-place rewrite, relocation and re-point in the build.

Before this, four tools each carried their own copy of the same three steps - "is the destination free?", "write the
payload", "rewrite the site that addresses it" - with the address arithmetic and the safety checks repeated in each:

    menu_patch.py        glyph lists into bank 4's slots, re-pointing an `LD HL` operand
    map_names.py         place names into bank 1's tail, re-pointing `17 x y 22 04 lo hi 01` records
    form_descriptions.py padded descriptions into bank 3's tail, re-pointing a 16-bit table
    item_names.py        item names into bank 9's tail, re-pointing a 16-bit table

Each new structure therefore cost a new script plus a new guard, which is the recurring cost this project kept paying.
Now the *engine* lives here once and the *data* lives in `script/repoints.py`: a region (where free space is, and how a
file offset in it is written as a pointer), a list of payloads, and the sites that address them. Adding a structure is
a table entry, not a program.

The safety contract is the same as the older tools, and it is what makes this safe to extend:

* a region must be **all zero in the Japan dump** - free space is claimed, never overwritten;
* a payload may only be placed where **both the dump and the build are still zero**;
* a site is rewritten only when its **current bytes are still exactly the dump's** - so a stale offset, or a second
  step that already patched the same bytes, stops the build instead of corrupting a neighbour;
* `verify()` reads every value back out of the finished ROM the way the game would.

Three pointer encodings cover every case found so far:

    u16     two bytes, `lo hi`, of a 0x4000-window address (bank 4 glyph lists, the bank 3 / bank 9 tables)
    rec24   three bytes, `lo hi bank` - the map records' and the 0x32613 array's name pointers

File offset and window address convert the same way for every bank: `file = bank*0x4000 + (addr - 0x4000)`.

    python -X utf8 tools/repoint.py --apply     # patch build/topnd_en.gbc in place
    python -X utf8 tools/repoint.py --check     # validate everything, write nothing
    python -X utf8 tools/repoint.py --spaces    # free space per region, and the largest zero runs in every bank
    python -X utf8 tools/repoint.py --audit     # read every relocation back out of the current build
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "script"))

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"


class RepointError(Exception):
    pass


def window_to_file(bank, addr):
    """0x4000-window address in `bank` -> file offset."""
    return bank * 0x4000 + (addr - 0x4000)


def file_to_window(bank, offset):
    """File offset in `bank` -> the 0x4000-window address the code sees."""
    return 0x4000 + (offset - bank * 0x4000)


class Region:
    """A stretch of free bytes in one bank, plus how a file offset inside it is written as a pointer."""

    __slots__ = ("name", "bank", "start", "end", "kind")

    def __init__(self, name, bank, start, end, kind="u16"):
        if kind not in ("u16", "rec24"):
            raise RepointError(f"{name}: unknown pointer kind {kind!r}")
        if not (bank * 0x4000 <= start < end <= (bank + 1) * 0x4000):
            raise RepointError(f"{name}: {start:#07X}..{end:#07X} is not inside bank {bank}")
        self.name, self.bank, self.start, self.end, self.kind = name, bank, start, end, kind

    def __repr__(self):
        return f"Region({self.name!r}, bank {self.bank}, {self.start:#07X}..{self.end:#07X}, {self.kind})"

    @property
    def size(self):
        return self.end - self.start

    def check_free(self, data, what="the Japan dump"):
        """Refuse a region that holds anything: relocations must claim space, never overwrite data."""
        span = data[self.start:self.end]
        if any(span):
            first = self.start + next(i for i, b in enumerate(span) if b)
            raise RepointError(f"{self.name}: {first:#07X} in {what} is not zero - refusing to relocate into it")

    def pointer(self, offset):
        """The bytes a site stores to address `offset`."""
        addr = file_to_window(self.bank, offset)
        if self.kind == "u16":
            return bytes([addr & 0xFF, addr >> 8])
        return bytes([addr & 0xFF, addr >> 8, self.bank])


class Rewrite:
    """A payload written at a fixed address, with the dump's bytes as the expected old value."""

    __slots__ = ("offset", "expected", "payload", "why")

    def __init__(self, offset, expected, payload, why):
        self.offset, self.expected, self.payload, self.why = offset, bytes(expected), bytes(payload), why


class Relocate:
    """A payload placed in a region, plus every site that addresses it."""

    __slots__ = ("region", "payload", "why", "sites")

    def __init__(self, region, payload, why, sites):
        self.region, self.payload, self.why, self.sites = region, bytes(payload), why, list(sites)


def find_rec24_sites(dump, target, bank, prefixes=(), array=None):
    """Every three-byte `lo hi bank` pointer to `target`, kept only where a known record shape or array proves it.

    A bare `lo hi` query matches by coincidence (the project has been bitten by that), so the third byte is part of the
    pattern and the caller supplies the proof: the two prefix shapes a map record uses, and the bounds of a pointer
    array.
    """
    pat = bytes([target & 0xFF, (target >> 8) & 0xFF, bank])
    sites, i = [], dump.find(pat, 0)
    while i >= 0:
        in_array = array is not None and array[0] <= i < array[1]
        shaped = dump[i - 2:i] in prefixes if i >= 2 else False
        if in_array or shaped:
            sites.append(i)
        i = dump.find(pat, i + 1)
    return sites


def find_u16_sites(dump, target, bank, lo=0, hi=None):
    """Every two-byte window pointer to `target` inside [lo, hi). `lo`/`hi` bound the search to a table or a code area."""
    addr = file_to_window(bank, target) if not (0 <= target < 0x4000) else target
    pat = bytes([addr & 0xFF, addr >> 8])
    hi = len(dump) if hi is None else hi
    sites, i = [], dump.find(pat, lo)
    while 0 <= i < hi:
        sites.append(i)
        i = dump.find(pat, i + 1)
    return sites


def read_ptr_table(dump, table, bank, max_entries=0x200):
    """Read a table of 16-bit 0x4000-window pointers into `bank`: [(entry_offset, target_file, raw_bytes)].

    Stops at the first entry that is not an address inside the bank, which is how both the item table (0x253F8) and the
    form-description table (0xC674) end. Callers that read a *build* should pass the entry count measured from the dump:
    English bytes can look like a valid CPU address (`WE` = 0x5745), which once made a self-stopping walk invent six
    entries.
    """
    out = []
    at = table
    for _ in range(max_entries):
        ptr = dump[at] | (dump[at + 1] << 8)
        if not (0x4000 <= ptr < 0x8000):
            break
        out.append((at, window_to_file(bank, ptr), bytes(dump[window_to_file(bank, ptr):])))
        at += 2
    return out


def make_codec():
    """decode/encode through the solved character table and the verified English glyph set."""
    import insert
    import charmap_solved as cs

    class Codec:
        @staticmethod
        def decode(raw):
            return cs.decode(raw, 0)

        @staticmethod
        def encode(text):
            out = bytearray()
            for ch in text:
                if ch not in insert.ENGLISH:
                    raise RepointError(f"{ch!r} is not a verified English character")
                out.append(insert.ENGLISH[ch])
            return bytes(out)

    return Codec


def plan_regions(plan, dump):
    """Validate every region is free in the dump, then hand each relocation its bump-allocated address.

    Returns (placements, rewrites) where a placement is (region, offset, payload, why, sites).
    """
    for region in {id(r): r for r in plan.regions}.values():
        region.check_free(dump)
    cursor = {}
    placements = []
    for entry in plan.relocations:
        at = cursor.get(id(entry.region), entry.region.start)
        if at + len(entry.payload) > entry.region.end:
            raise RepointError(f"{entry.region.name} is full: {entry.why!r} needs {len(entry.payload)} bytes "
                               f"at {at:#07X}, the region ends at {entry.region.end:#07X}")
        if not entry.sites:
            raise RepointError(f"{entry.why!r} would be written at {at:#07X} but nothing addresses it")
        cursor[id(entry.region)] = at + len(entry.payload)
        placements.append((entry.region, at, entry.payload, entry.why, entry.sites))
    return placements, plan.rewrites


def apply(image, dump, plan):
    """Write every rewrite and relocation into `image` (a bytearray). Returns a list of (offset, size, why)."""
    placements, rewrites = plan_regions(plan, dump)
    touched = []

    for rw in rewrites:
        end = rw.offset + len(rw.expected)
        if len(rw.payload) > len(rw.expected):
            raise RepointError(f"{rw.why}: {len(rw.payload)} bytes will not fit the {len(rw.expected)} the dump holds")
        if dump[rw.offset:end] != rw.expected:
            raise RepointError(f"{rw.why}: {rw.offset:#07X} holds {dump[rw.offset:end].hex(' ')}, "
                               f"expected {rw.expected.hex(' ')}")
        if bytes(image[rw.offset:end]) != rw.expected:
            raise RepointError(f"{rw.why}: the build at {rw.offset:#07X} is no longer the dump (stale offset?)")
        # Pad the remainder of the slot with 0x00 so a shorter English cannot leave the Japanese tail behind.
        image[rw.offset:end] = rw.payload + b"\x00" * (len(rw.expected) - len(rw.payload))
        touched.append((rw.offset, len(rw.expected), rw.why))

    for region, at, payload, why, sites in placements:
        if any(dump[at:at + len(payload)]) or any(image[at:at + len(payload)]):
            raise RepointError(f"{why}: destination {at:#07X} is not free in both the dump and the build")
        image[at:at + len(payload)] = payload
        touched.append((at, len(payload), why))
        new = region.pointer(at)
        for site in sites:
            old = dump[site:site + len(new)]
            if bytes(image[site:site + len(new)]) != old:
                raise RepointError(f"{why}: site {site:#07X} reads {bytes(image[site:site + len(new)]).hex(' ')}, "
                                   f"expected {old.hex(' ')}")
            image[site:site + len(new)] = new
            touched.append((site, len(new), f"{why} (re-point)"))
    return touched


def verify(built, dump, plan):
    """Read every relocation back out of `built` and confirm the site now addresses the payload."""
    placements, rewrites = plan_regions(plan, dump)
    bad = []
    for rw in rewrites:
        got = bytes(built[rw.offset:rw.offset + len(rw.payload)])
        want = rw.payload
        if len(got) != len(want) or (got and got[0] != want[0]):
            bad.append(f"{rw.why}: {rw.offset:#07X} reads {got!r}, expected {want!r}")
    for region, at, payload, why, sites in placements:
        if bytes(built[at:at + len(payload)]) != payload:
            bad.append(f"{why}: payload at {at:#07X} is not what the plan places there")
        for site in sites:
            raw = built[site:site + 3 if region.kind == "rec24" else site + 2]
            target = raw[0] | (raw[1] << 8)
            target_file = window_to_file(region.bank, target) if target >= 0x4000 else target
            if target_file != at:
                bad.append(f"{why}: site {site:#07X} points at {target_file:#07X}, expected {at:#07X}")
    if bad:
        raise RepointError("; ".join(bad[:6]))
    return f"{len(placements)} relocation(s) over {sum(len(s) for *_x, s in placements)} site(s), " \
           f"{len(rewrites)} in-place rewrite(s)"


def zero_runs(data, minimum=16):
    """Every run of >= `minimum` zero bytes, longest first - where new data could safely live."""
    runs, start = [], None
    for i, b in enumerate(data):
        if b == 0:
            if start is None:
                start = i
        elif start is not None:
            if i - start >= minimum:
                runs.append((i - start, start))
            start = None
    if start is not None and len(data) - start >= minimum:
        runs.append((len(data) - start, start))
    runs.sort(reverse=True)
    return runs


def main():
    ap = argparse.ArgumentParser(description="apply the declarative data patches")
    ap.add_argument("--apply", action="store_true", help="write build/topnd_en.gbc")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--spaces", action="store_true", help="report free space, per declared region and per bank")
    ap.add_argument("--audit", action="store_true", help="read the relocations back out of the current build")
    ap.add_argument("--min", type=int, default=64, help="smallest zero run --spaces reports")
    args = ap.parse_args()

    import repoints                      # script/repoints.py: the data

    dump = ROM.read_bytes()

    if args.spaces:
        print("regions this step owns (bump-allocated, in table order):")
        for region in {id(r): r for r in repoints.REGIONS}.values():
            state = "free" if not any(dump[region.start:region.end]) else "NOT ZERO - unusable"
            print(f"  bank {region.bank:3d} {region.start:#07X}..{region.end:#07X} "
                  f"{region.size:5d} bytes  {region.name}  [{state}]")
        print("\nfree space other build steps own (free in the dump, but claimed later in the build - do not take these):")
        for name, bank, start, end, owner in repoints.FREESPACE:
            state = "zero in the dump" if not any(dump[start:end]) else "holds the dump's own data"
            print(f"  bank {bank:3d} {start:#07X}..{end:#07X} {end - start:5d} bytes  {name}  [{state}]  {owner}")
        print(f"\nlargest zero run >= {args.min} bytes in each bank (candidates for a new region):")
        seen = set()
        for size, start in zero_runs(dump, args.min):
            bank = start // 0x4000
            if bank in seen:
                continue
            seen.add(bank)
            print(f"  bank {bank:3d} {start:#07X} {size:5d} bytes")
        return 0

    plan = repoints.plan(dump, make_codec())

    if args.audit:
        built = BUILD.read_bytes()
        try:
            print(f"== {verify(built, dump, plan)}")
        except RepointError as exc:
            print(f"FAIL {exc}")
            return 1
        return 0

    if not BUILD.is_file():
        raise SystemExit(f"{BUILD} does not exist - run tools/build.py first")
    image = bytearray(BUILD.read_bytes())
    touched = apply(image, dump, plan)
    for offset, size, why in touched:
        print(f"  {offset:#07X} {size:3d}B  {why}")
    if args.check:
        print("== check only, nothing written")
        return 0
    if args.apply:
        BUILD.write_bytes(bytes(image))
        print(f"== wrote {BUILD.relative_to(ROOT)}")
        return 0
    print("== nothing to do: pass --apply, --check, --audit or --spaces")
    return 0


if __name__ == "__main__":
    sys.exit(main())
