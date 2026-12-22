"""name_patch.py: translate the battle vocabulary - bank 71's six name tables - as a build step.

Enemy, attack, magic and move names are not 0x00-terminated dialogue strings in a text bank; they are reached through
eight 4-byte pointer tables in bank 71 ('LO HI BANK 00', a 24-bit pointer), which is the bank D9 excluded from the text
corpus. insert.py cannot see them and menu_patch.py does not own them, so they get their own step.

How it writes, and why this way (measured, not assumed):

  * A record's three address bytes are rewritten to point at an English string in BANK 126's free space
    (0x1F8000..0x1FBFFF, all 0x00 in the Japan dump). That relocation is what makes full-length names possible: the
    strings are packed back to back in slots of 2..8 bytes, so fitting English in place would abbreviate everything.
  * The reader HONOURS the record's bank byte. Proven on screen: with the magic record at 0x11C7A1 repointed from
    0x6C3A/0x47 to 0x4001/0x7E, the battle's name panel drew FIREBALL out of bank 126 (work/run2/mkprobe3.py plus the
    player's own slot-2 savestate, work/run2/scan_text.py). That was the one open question in
    docs/archive/handoff-battle-names.md.
  * The original strings are left untouched; only the records move, so nothing that reads bank 71 directly changes.

Rules, enforced (a violation aborts instead of writing a half-patched ROM):
  1. every record's target must decode, and must have a line in script/names_en.txt;
  2. the English must be inside insert.ENGLISH (uppercase, no lowercase, no ASCII full stop);
  3. it must fit its field: SEVEN characters for a monster name (the enemy panel's field is window columns 12..18,
     measured from the savestate, and the longest Japanese monster name is 7), 14 for the other tables (that box
     resizes to the name; a 16-character name was measured on screen with its borders still visible);
  4. a record must still be the 'LO HI 47 00' pointer it was in the Japan dump - an offset that lands elsewhere is
     refused rather than written;
  5. the free space must still be 0x00 where the blob goes, so a second apply cannot stack or overlap.

    python -X utf8 tools/name_patch.py --report   # the whole plan, writes nothing
    python -X utf8 tools/name_patch.py            # patch build/topnd_en.gbc in place
    python -X utf8 tools/name_patch.py --check    # validate only
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"
NAMES = ROOT / "script" / "names_en.txt"

TABLE_BANK = 0x47       # every record points inside bank 71; the strings live at file 0x11C000 + (addr - 0x4000)
TABLE_FILE = 0x11C000
FREE_BASE = 0x1F8000    # bank 126 (0x7E) starts here: file 0x1F8000 -> cpu 0x4000
FREE_START = 0x1F8001   # first free byte (0x1F8000 itself is the dump's only non-zero byte in the bank)
FREE_END = 0x1FC000     # bank 127 starts here; not needed - the whole vocabulary is under 5 KB
FREE_BANK = 0x7E
SKILL_LIST = 0x1FA000
SKILL_CALLS = (0x13A954, 0x3913E, 0x10D7E, 0x21931, 0x2E5E2)
SKILL_LOOKUP = 0x11FF20
# These skill lists print eight cells. Keep the other callers of
# 47:4FA1 on the full vocabulary. BC = 6000 + 9*C for type 3, A = bank 7E.
SKILL_CODE = bytes.fromhex(
    "78 fe 03 c2 a1 4f 79 fe c8 ca a1 4f fe d8 d2 a1 4f "
    "e5 06 00 60 69 29 29 29 09 01 00 60 09 44 4d e1 3e 7e c9")
SKILL_SHORT = {
    2:"ICE PIN", 4:"ROCK HIT", 5:"BOLT", 7:"FIREWIND", 8:"ICE GALE", 9:"WHIRL",
    13:"ROCK MT", 14:"BOLT CUT", 16:"DIVINE", 17:"TSUNAMI", 18:"QUAKE II",
    20:"VOID", 21:"WRATH", 22:"AID", 28:"REVIVE", 29:"REBIRTH", 30:"DEMON",
    31:"FALL DEW", 32:"FANG HIT", 33:"VOID CUT", 34:"RED EDGE", 35:"SKY CUT",
    36:"TWIN ONI", 37:"IAI CUT", 40:"ROAR",
    43:"PHOENIX", 44:"ZAP MINE", 47:"FIRESHOT", 48:"ICE SHOT", 50:"SOAR",
    52:"EAGLE", 58:"CAMO", 59:"ONE HIT", 60:"BOLT HIT", 61:"RED LILY",
    62:"SICKLE", 63:"LEAF", 67:"FINISH", 68:"FIRE CUT", 69:"SWALLOW",
    70:"RAIJIN", 71:"HOLY RAY", 72:"IRONWALL", 73:"DUALCAST", 74:"ROCK RAY",
    75:"SPIN", 76:"ROCK CUT", 78:"CURSE", 79:"DANCE", 81:"POSE", 86:"CHARM",
    88:"JUDGE", 89:"POT HITS", 90:"SPECIAL", 94:"DRAGON", 95:"CRUSH",
    96:"KISS", 97:"DWARFS", 98:"POISON", 99:"SLIPPERS", 100:"VOID X2",
    101:"RIFT", 103:"GLOW CUT", 108:"BOMB", 109:"D LASER", 110:"D BEAM",
    111:"TETRA", 112:"TETRA X", 118:"HELM CUT", 119:"WIND CUT", 120:"CLONE",
    121:"HEART", 122:"W RING", 123:"W BEAM", 124:"TYPHOON", 127:"VORTEX",
    129:"METEORS", 130:"DEATH", 131:"EXCAL", 133:"HAMMER", 134:"MIST",
    135:"ACID", 136:"STOP", 137:"DUST", 141:"ICEBLOCK", 142:"SNOOZE",
    143:"PONYON", 144:"SMILE II", 145:"CRYSTAL", 147:"FEATHER", 148:"WAVE",
    149:"FLAME", 151:"HOT FIST", 153:"AIR CUT", 154:"SHARK", 158:"BURN",
    159:"FREEZE", 160:"AIR HIT", 161:"DIRT HIT", 162:"SPARK", 163:"DARK HIT",
    164:"ZAP", 168:"DASH ATK", 169:"PRESS", 170:"PSY PIN", 171:"CUT RUSH",
    173:"PIERCE", 174:"FINISHER", 175:"DELAY", 176:"SHOCK", 177:"AIRSLICE",
    178:"DUAL HIT", 179:"STUN", 180:"PSY LIFT", 181:"STARFALL", 182:"BURST",
    183:"PRESS", 185:"ICE EDGE", 186:"MALLET", 187:"CRAB RUN", 188:"KICK",
    190:"ZAP EDGE", 191:"DARK ZAP", 194:"SHIELD", 195:"PROTECT", 197:"ROCK LIP",
    198:"SKY KICK", 199:"SHADOW",
}
BANK_WINDOW = 0x4000

# (name, record table offset, record count, max characters)
TABLES = [
    ("attack", 0x11C025, 66, 14),
    ("attack_copy", 0x11C1B5, 66, 14),
    ("costume", 0x11C345, 268, 14),
    ("magic", 0x11C79D, 200, 14),
    ("move", 0x11CAC1, 15, 14),
    ("monster", 0x11CBAD, 243, 7),
]


class PatchError(Exception):
    pass


def english_set():
    import insert
    return insert.ENGLISH


def load_names():
    """script/names_en.txt -> {japanese: english}. Japanese keys are matched with trailing padding stripped."""
    if not NAMES.is_file():
        raise PatchError(f"{NAMES.relative_to(ROOT)} is missing")
    table = {}
    for lineno, line in enumerate(NAMES.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "\t" not in line:
            raise PatchError(f"{NAMES.name}:{lineno}: no tab between the Japanese and the English")
        ja, en = line.split("\t", 1)
        ja, en = ja.rstrip(), en.rstrip()
        if not ja or not en:
            raise PatchError(f"{NAMES.name}:{lineno}: empty column")
        if ja in table and table[ja] != en:
            raise PatchError(f"{NAMES.name}:{lineno}: {ja} is already {table[ja]!r}, cannot also be {en!r}")
        table[ja] = en
    allowed = english_set()
    for ja, en in table.items():
        for ch in en:
            if ch not in allowed:
                raise PatchError(f"{ja} -> {en!r}: character {ch!r} is not in insert.ENGLISH")
    return table


def string_at(dump, file_off):
    return dump[file_off:dump.index(b"\x00", file_off)]


def records(dump):
    """Every text record of the six tables, in table order."""
    out = []
    for name, start, count, limit in TABLES:
        for i in range(count):
            off = start + i * 4
            lo, hi, bank, zero = dump[off:off + 4]
            cpu = lo | (hi << 8)
            if bank != TABLE_BANK or zero != 0x00 or not BANK_WINDOW <= cpu < 0x8000:
                raise PatchError(f"{name} record {i} at {off:#07X} is not a text pointer "
                                 f"({lo:02X} {hi:02X} {bank:02X} {zero:02X})")
            file_off = TABLE_FILE + (cpu - BANK_WINDOW)
            raw = string_at(dump, file_off)
            try:
                ja = cs.decode(raw, 0)
            except Exception as exc:  # noqa: BLE001
                raise PatchError(f"{name} record {i} at {off:#07X} -> {file_off:#07X} does not decode: {exc}") from exc
            out.append({"table": name, "index": i, "off": off, "file": file_off, "raw": raw,
                        "ja": ja, "limit": limit})
    return out


def plan(dump, names=None):
    """Return (blob, blob_at, writes, report). Deterministic: allocation follows first appearance."""
    if names is None:
        names = load_names()
    recs = records(dump)
    missing = []
    allocated = {}
    blob = bytearray()
    writes = []
    for rec in recs:
        key = rec["ja"].rstrip()
        if key not in names:
            missing.append(rec)
            continue
        en = names[key]
        if len(en) > rec["limit"]:
            raise PatchError(f"{rec['ja']} ({rec['table']} rec {rec['index']}) -> {en!r} is {len(en)} characters, "
                             f"the field holds {rec['limit']}")
        if key not in allocated:
            allocated[key] = FREE_START + len(blob)
            blob += en.encode("ascii") + b"\x00"
        at = allocated[key]
        cpu = BANK_WINDOW + (at - FREE_BASE)
        writes.append((rec["off"], bytes([cpu & 0xFF, cpu >> 8, FREE_BANK, 0x00]),
                       f"{rec['table']} {rec['index']}: {key} -> {en} at {at:#07X}"))
    if missing:
        lines = [f"  {r['table']} rec {r['index']} {r['off']:#07X} {r['file']:#07X} {r['ja']}" for r in missing[:40]]
        raise PatchError(f"{len(missing)} record(s) have no translation in {NAMES.name}:\n" + "\n".join(lines))
    if FREE_START + len(blob) >= FREE_END:
        raise PatchError(f"the English blob ({len(blob)} bytes) does not fit before {FREE_END:#07X}")
    report = {"records": len(recs), "unique": len(allocated), "bytes": len(blob), "writes": writes}
    return bytes(blob), FREE_START, writes, report


def skill_patches(dump, names):
    data = bytearray()
    for rec in records(dump):
        if rec["table"] not in ("magic", "move"):
            continue
        index = rec["index"]
        if rec["table"] == "move":
            # 47:4FA1 indexes both tables relative to 479D. 0xC8 is a hole.
            if index == 0:
                data.extend(bytes(9))
            index += 168  # moves duplicate magic entries 168..182
        if len(data) != 9 * ((rec["off"] - 0x11C79D) // 4):
            raise PatchError("Unexpected skill table layout")
        label = SKILL_SHORT.get(index, names[rec["ja"].rstrip()])
        if not 1 <= len(label) <= 8 or not set(label) <= english_set().keys():
            raise PatchError(f"Invalid battle list skill: {label}")
        data.extend(label.encode("ascii").ljust(8) + b"\0")
    return ((SKILL_LIST, bytes(len(data)), bytes(data)),
            (SKILL_LOOKUP, bytes(len(SKILL_CODE)), SKILL_CODE),
            *((site, bytes.fromhex("cd f7 04 a1 4f 47"), bytes.fromhex("cd f7 04 20 7f 47"))
              for site in SKILL_CALLS))


def apply(image, dump=None, check_only=False):
    """Write the relocated strings and repointed records into image (a bytearray). Returns the report."""
    if dump is None:
        dump = ROM.read_bytes()
    blob, at, writes, report = plan(dump)
    if at + len(blob) > SKILL_LIST:
        raise PatchError("Vocabulary overlaps battle list")
    for pos, old, new in skill_patches(dump, load_names()):
        if dump[pos:pos+len(old)] != old or image[pos:pos+len(old)] not in (old, new):
            raise PatchError(f"Unexpected skill list bytes at {pos:X}")
        if not check_only:
            image[pos:pos+len(new)] = new
    if any(dump[at:at + len(blob)]):
        raise PatchError(f"free space at {at:#07X} is not empty in the Japan dump - refusing to overwrite")
    if check_only:
        return report
    existing = bytes(image[at:at + len(blob)])
    if existing != bytes(len(blob)) and existing != blob:
        raise PatchError(f"{at:#07X} already holds non-zero bytes that are not this vocabulary - "
                         f"is the ROM patched with something else?")
    image[at:at + len(blob)] = blob
    for off, payload, why in writes:
        cur = bytes(image[off:off + 4])
        want = bytes(dump[off:off + 4])
        if cur != want and cur != payload:
            raise PatchError(f"{off:#07X} holds {cur.hex(' ')} but the dump has {want.hex(' ')} ({why})")
        image[off:off + 4] = payload
    return report


def unused(names, dump):
    used = {r["ja"].rstrip() for r in records(dump)}
    return {k: v for k, v in names.items() if k not in used}


def target_file(bank, cpu):
    """A 24-bit pointer -> file offset. This is the mapping the game itself does when it switches banks."""
    return bank * 0x4000 + (cpu - BANK_WINDOW)


def verify(image, dump=None, names=None):
    """Assert that every record in 'image' reaches the English its Japanese source translates to.

    This is the guard docs/archive/handoff-battle-names.md asked for: a stale or half-applied repoint is invisible in the text
    corpus (these strings are not in any extract) and would only show up in a battle, so it is checked by decoding every
    record through its own table the way the game's reader does - honouring the bank byte.
    """
    dump = ROM.read_bytes() if dump is None else dump
    names = load_names() if names is None else names
    bad = []
    for rec in records(dump):
        lo, hi, bank, zero = image[rec["off"]:rec["off"] + 4]
        cpu = lo | (hi << 8)
        try:
            at = target_file(bank, cpu)
            got = image[at:image.index(b"\x00", at)].decode("ascii")
        except (ValueError, UnicodeDecodeError) as exc:
            bad.append((rec, f"unreadable pointer {cpu:04X}/{bank:02X}: {exc}"))
            continue
        want = names[rec["ja"].rstrip()]
        if got != want:
            bad.append((rec, f"reads {got!r}, expected {want!r}"))
    if bad:
        rec, why = bad[0]
        raise PatchError(f"{len(bad)} record(s) do not reach their translation, first: "
                         f"{rec['table']} rec {rec['index']} at {rec['off']:#07X} ({rec['ja']}) {why}")
    for pos, _, new in skill_patches(dump, names):
        if image[pos:pos+len(new)] != new:
            raise PatchError(f"Battle list mismatch at {pos:X}")
    return f"{len(records(dump))} records and 215 skill labels decode to English"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", action="store_true", help="print the plan, write nothing")
    ap.add_argument("--check", action="store_true", help="validate the names against the dump, write nothing")
    ap.add_argument("--rom", default=str(BUILD), help="ROM to patch (default: build/topnd_en.gbc)")
    args = ap.parse_args()

    dump = ROM.read_bytes()
    names = load_names()
    blob, at, writes, report = plan(dump, names)
    print(f"== {report['unique']} unique names -> {report['bytes']} bytes at {at:#07X} (bank {FREE_BANK:02X}), "
          f"{report['records']} records repointed")
    extra = unused(names, dump)
    if extra:
        print(f"== note: {len(extra)} line(s) in {NAMES.name} match no record: {', '.join(list(extra)[:8])}")
    if args.report:
        by_table = {}
        for off, payload, why in writes:
            by_table.setdefault(why.split()[0], []).append(why)
        for name, _s, _c, limit in TABLES:
            rows = by_table.get(name, [])
            print(f"-- {name}: {len(rows)} records (max {limit} characters)")
            for why in rows:
                print("   " + why)
        return
    if args.check:
        print("== names valid for every record")
        return
    rom = Path(args.rom)
    image = bytearray(rom.read_bytes())
    apply(image, dump)
    rom.write_bytes(bytes(image))
    print(f"== patched {rom.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
