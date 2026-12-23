"""menu_names.py: spell out the names that the 2 MiB base had to shorten (D58). Wording: script/menu_name_list.py.

Every list keeps its place and its number of tiles. A name must fit the tiles of the narrowest field that shows it, and
the build stops if one does not.

    python -X utf8 tools/menu_names.py            # print every name with its width, to read it through
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "script"), str(ROOT / "tools"), str(ROOT / "tools" / "research")]

import costume_names  # noqa: E402
import insert  # noqa: E402
import menu_case  # noqa: E402
import menu_name_list as data  # noqa: E402
import menu_text  # noqa: E402
import name_patch  # noqa: E402
import repoints  # noqa: E402

NEW_BANK = 0x7E
NEW_START, NEW_END = 0x1FA800, 0x1FC000             # empty in the base; the skill list of the base ends at 1FA797
LIST_FIELD, HEADER_FIELD, PANEL_FIELD, TRAIT_FIELD, MESSAGE_FIELD = 8, 7, 7, 5, 18

EFFECT_TABLE = 0x120145                             # battle messages, four bytes each: address, bank, 0
STOLEN = bytes.fromhex("3E 4F CD D9 06 11 7D 61")   # LD A,4F / CALL 06D9 / LD DE,617D: "stolen", after an item's name
STOLEN_BANK, STOLEN_ADDRESSES = 0x12002E, (0x120033, 0x120042)
OLD_TRAITS = (0x145E7, 0x1463C)                     # repoints.py moved these strings away; nothing points here
COMMAND_BANK, COMMAND_ADDRESS = 0x13A11E, 0x13A123  # LD A,4F and LD DE,5F91 in the code that prints the command menu
SKILL_JUMP = bytes.fromhex("C3 A1 4F")              # the skill lists look names up in the full table


class Width:
    def __init__(self, tables):
        self.lookup, self.widths = tables[0], tables[1]

    def __call__(self, text):       # without the empty column after the last letter
        return sum(self.widths[self.lookup[insert.DIALOGUE[char] - 0x20]] for char in text) - 1

    def check(self, text, tiles):
        if self(text) > tiles * 8:
            raise ValueError(f"{text!r} is {self(text)} pixels wide, its field has {tiles * 8}")
        return text


def encode(text):
    return bytes(insert.DIALOGUE[char] for char in text)


def text_at(rom, at):
    return bytes(rom[at:rom.index(0, at)])


def target(rom, at, bank):
    return bank * 0x4000 - 0x4000 + int.from_bytes(rom[at:at + 2], "little")


def edits(base, dump, tables):
    """[(address, new bytes)] on top of the 2 MiB base. Text in the ranges of script/menu_casing.py is still in capitals."""
    width, out, blob, placed = Width(tables), [], bytearray(), {}

    def store(raw):
        if raw not in placed:
            placed[raw] = NEW_START + len(blob)
            blob.extend(raw + b"\0")
        return placed[raw]

    def far(at, raw):
        out.append((at, (store(raw) - NEW_BANK * 0x4000 + 0x4000).to_bytes(2, "little") + bytes((NEW_BANK,))))

    # item lists: the entry of the full name instead of the short label
    for index, (_japanese, full) in repoints.ITEM_NAMES.items():
        if full in data.SHORT_ITEMS:
            continue
        width.check(menu_case.title(full), LIST_FIELD)
        entry = repoints.ITEMS_TABLE + 2 * index
        if text_at(base, target(base, entry, 9)) != insert.encode(full):
            raise ValueError(f"item {index} is not {full!r}")
        out.append((costume_names.LIST_TABLE + entry - 0x25354, bytes(base[entry:entry + 2])))

    # skill lists
    names = name_patch.load_names()
    records = name_patch.records(dump)
    for record in records:
        if record["table"] in ("magic", "move"):
            width.check(menu_case.title(names[record["ja"].rstrip()]), LIST_FIELD)
    out.append((name_patch.SKILL_LOOKUP, SKILL_JUMP))

    # costumes, in all three tables
    unknown = set(data.COSTUMES) - set(costume_names.NAMES.values())
    if unknown:
        raise ValueError(f"no such costumes: {sorted(unknown)}")
    full = {japanese: data.COSTUMES.get(name, name) for japanese, name in costume_names.NAMES.items()}
    for name in full.values():
        width.check(menu_case.title(name), HEADER_FIELD)
    out += costume_names.plan(dump, full, None)

    # monsters
    left = set(data.MONSTERS)
    for record in records:
        if record["table"] != "monster":
            continue
        short = names[record["ja"].rstrip()]
        width.check(menu_case.title(data.MONSTERS.get(short, short)), PANEL_FIELD)
        if short in data.MONSTERS:
            left.discard(short)
            far(record["off"], encode(menu_case.title(data.MONSTERS[short])))
    if left:
        raise ValueError(f"no such monsters: {sorted(left)}")

    # personalities, into the space their first table no longer uses
    start, end = OLD_TRAITS
    raw = bytearray()
    for entry, short, name in data.PERSONALITIES:
        if text_at(base, target(base, entry, 5)) != insert.encode(short):
            raise ValueError(f"personality at {entry:06X} is not {short!r}")
        width.check(menu_case.title(name), TRAIT_FIELD)
        text = insert.encode(name) + b"\0"
        if text not in raw:                         # both children share some words
            raw += text
        out.append((entry, (start + raw.index(text) - 0x10000).to_bytes(2, "little")))
    if len(raw) > end - start:
        raise ValueError("the personalities do not fit")
    out.append((start, bytes(raw.ljust(end - start, b"\0"))))

    # battle messages and the command menu
    for index, (short, name) in data.EFFECTS.items():
        entry = EFFECT_TABLE + 4 * index
        if text_at(base, target(base, entry, base[entry + 2])) != insert.encode(short):
            raise ValueError(f"battle message {index} is not {short!r}")
        far(entry, encode(width.check(name, MESSAGE_FIELD)))
    if not base.startswith(STOLEN, STOLEN_BANK - 1) or base[STOLEN_ADDRESSES[1] - 1:STOLEN_ADDRESSES[1] + 2] != b"\x21\x7D\x61":
        raise ValueError("the message for stolen items changed")
    address = store(encode(data.STOLEN)) - NEW_BANK * 0x4000 + 0x4000
    out.append((STOLEN_BANK, bytes((NEW_BANK,))))
    out += [(at, address.to_bytes(2, "little")) for at in STOLEN_ADDRESSES]
    rows = [row.split("}") for row in data.COMMANDS.split("|")]
    for left_side, right_side in rows:
        width.check(left_side, menu_text.SECOND_COLUMN)
        width.check(right_side, 10 - menu_text.SECOND_COLUMN)
    if base[COMMAND_BANK - 1:COMMAND_BANK + 1] != b"\x3E\x4F" or base[COMMAND_ADDRESS - 1:COMMAND_ADDRESS + 2] != b"\x11\x91\x5F":
        raise ValueError("the code that prints the battle command menu changed")
    commands = b"\x01".join(bytes((menu_text.TO_COLUMN,)).join(encode(side) for side in row) for row in rows)
    address = store(commands) - NEW_BANK * 0x4000 + 0x4000
    out += [(COMMAND_BANK, bytes((NEW_BANK,))), (COMMAND_ADDRESS, address.to_bytes(2, "little"))]

    if NEW_START + len(blob) > NEW_END or any(base[NEW_START:NEW_START + len(blob)]):
        raise ValueError("no room for the new names in bank 7E")
    out.append((NEW_START, bytes(blob)))
    return out


def apply(rom, dump, tables):
    """Install the names in the 4 MiB build while it still equals the base. Dialogue is measured with the new names."""
    changes = edits(bytes(rom), dump, tables)
    for at, new in changes:
        rom[at:at + len(new)] = new
    return {"edits": len(changes), "bytes": sum(len(new) for _at, new in changes)}


def main():
    import vwf_rom_harness
    tables = vwf_rom_harness.font_tables(vwf_rom_harness.font.MENU)
    width = Width(tables)
    edits((ROOT / "build" / "topnd_en.gbc").read_bytes(), insert.ROM.read_bytes(), tables)
    for title, table, tiles in (("costumes", data.COSTUMES, HEADER_FIELD), ("monsters", data.MONSTERS, PANEL_FIELD)):
        print(f"-- {title}, {tiles * 8} pixels")
        for short, name in table.items():
            print(f"{width(menu_case.title(name)):3} {short:8} {menu_case.title(name)}")


if __name__ == "__main__":
    main()
