"""form_descriptions.py: make every costume-form description fill the encyclopedia page's text field.

The costume encyclopedia (the change menu's `SEE`) prints each form's description into **32 glyph cells** (tiles
0x6D..0x8C, two rows of 16) and clears nothing: the cells after the string keep whatever the previously viewed costume
left there. A description shorter than 32 cells therefore shows the previous costume's tail as garbage
(`START HERE。NE。` in the beta16 playfield), and a description longer than that is silently truncated by the page.

So this step pads every description to exactly **32 cells** with spaces. Strings that no longer fit their own slot (the
gap to the next table entry's string) are copied into bank 3's zero tail and their table entry is repointed.

The descriptions are addressed by a 16-bit table at file **0xC674** (bank 3; CPU addresses, one per form, 94 entries).

    python -X utf8 tools/form_descriptions.py            # patch build/topnd_en.gbc
    python -X utf8 tools/form_descriptions.py --check    # validate only
    python -X utf8 tools/form_descriptions.py --list     # show every description and what the page can show

Order: after insert.py and menu_patch.py (it pads the translated strings).
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

TABLE = 0xC674          # bank 3, 16-bit CPU addresses, one per form
BANK = 0x4000           # bank-3 CPU address -> 0xC000 + (addr - 0x4000)
TAIL = 0xFA80           # first free byte of bank 3's zero tail (0xFA71 holds beta15's "MEL")
TAIL_END = 0xFF20       # tools/quiz_answers.py owns the rest of the tail
CELLS = 32              # the page's two rows of 16
FILL = 0x20             # space


class DescError(Exception):
    pass


def cpu_to_file(addr):
    return 0xC000 + (addr - BANK)


def file_to_cpu(off):
    return BANK + (off - 0xC000)


def entries(rom, count=None):
    """(table offset, file offset) for every description, in table order.

    `count` is how many entries to read. Pass it when reading the BUILD: the table ends where the first description
    string begins, and our English bytes there can look like CPU addresses (`WE` = 0x5745), which made a self-stopping
    walk invent six extra entries. The count itself always comes from the Japan dump.
    """
    out = []
    at = TABLE
    while True:
        if count is not None and len(out) >= count:
            break
        ptr = rom[at] | (rom[at + 1] << 8)
        if not (BANK <= ptr < 0x8000):
            if count is not None:
                raise DescError(f"table entry {len(out)} at {at:#06x} is not a bank-3 address: {ptr:#06x}")
            break
        out.append((at, cpu_to_file(ptr)))
        at += 2
        if at > TABLE + 0x400:
            raise DescError("the description table runs away - the layout changed")
    return out


def slots(rows, dump):
    """Byte slot of each description: up to the next entry's string (the table order matches the string order)."""
    out = []
    for i, (_, off) in enumerate(rows):
        # rows already hold FILE offsets (entries() converts once); converting again here was the bug that let a
        # 33-byte padded string overwrite its neighbour: every slot came out as a huge number, so nothing was moved.
        end = rows[i + 1][1] if i + 1 < len(rows) else dump.find(b"\x00", off) + 1
        if end <= off:
            raise DescError(f"slot for {off:#06x} is empty - the table order is not the string order")
        if end - off > 0x100:
            raise DescError(f"slot for {off:#06x} is {end - off} bytes - the table looks wrong")
        out.append(end - off)
    return out


def pad(image, dump):
    """Pad every description in `image` to CELLS, in place. Returns (rows, padded, moved, tail)."""
    rows = entries(dump)
    count = len(rows)
    rows = entries(image, count)          # the build's table - entries may have been repointed already
    if len(rows) < 10:
        raise DescError(f"only {len(rows)} descriptions found - the table moved?")
    slot = slots(rows, image)
    padded = moved = 0
    tail = TAIL
    for i, (table_at, off) in enumerate(rows):
        text = bytes(image[off:image.find(b"\x00", off)])
        if len(text) >= CELLS:
            continue                                  # already fills the field (a longer one is truncated by the page)
        fill = text + bytes([FILL]) * (CELLS - len(text)) + b"\x00"
        if len(fill) <= slot[i]:
            image[off:off + len(fill)] = fill
            padded += 1
            continue
        while tail + len(fill) > TAIL_END:
            raise DescError("bank 3's zero tail is full")
        if any(image[tail + k] or dump[tail + k] for k in range(len(fill))):
            raise DescError(f"tail {tail:#06x} is not free")
        image[tail:tail + len(fill)] = fill
        new = file_to_cpu(tail)
        image[table_at] = new & 0xFF
        image[table_at + 1] = new >> 8
        print(f"  {off:#06x} -> {tail:#06x}: {text[:22]!r} padded to {CELLS}")
        tail += len(fill)
        moved += 1
    return rows, padded, moved, tail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="validate, write nothing")
    ap.add_argument("--list", action="store_true", help="print every description with its length")
    args = ap.parse_args()

    dump = ROM.read_bytes()
    image = bytearray(BUILD.read_bytes())

    if args.list:
        count = len(entries(dump))
        rows = entries(image, count)              # the build's own table - entries may have been repointed
        short = long_ = 0
        for i, (_, off) in enumerate(rows):
            text = bytes(image[off:image.find(b"\x00", off)])
            note = ""
            if len(text) < CELLS:
                note = f"short by {CELLS - len(text)} (leftover risk)"
                short += 1
            elif len(text) > CELLS:
                note = f"TRUNCATED on this page: {text[CELLS:]!r}"
                long_ += 1
            print(f"{i:2d} {off:#06x} {len(text):2d} {text!r}  {note}")
        print(f"== {len(rows)} descriptions: {short} short, {long_} longer than the {CELLS}-cell field")
        return

    rows, padded, moved, tail = pad(image, dump)
    import insert
    insert.fix_checksum(image)
    print(f"== {len(rows)} description(s): {padded} padded in place, {moved} moved to the tail (ends {tail:#06x})")
    if args.check:
        print("== check only, nothing written")
        return
    BUILD.write_bytes(bytes(image))
    print(f"== wrote {BUILD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
