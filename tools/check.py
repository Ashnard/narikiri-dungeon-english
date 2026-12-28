"""check.py: the guards that keep this translation honest. Run it before every commit.

Tests, cheapest first:
  1. the dump matches rom.sha1
  2. the character table still decodes ten verbatim ROM strings (the charmap self-test)
  3. an insert with no translations reproduces the input ROM byte for byte (no accidental corruption)
  4. every text string decodes and re-encodes to the same characters at the same length
  5. every string in script/translations.txt exists, still matches the ROM, and fits its slot
  6. overlapping translated strings agree, except for the known SKL body aliases
  7. a translation aimed at a 24-bit pointer record is refused (the D9 guard)
  8. a built ROM differs from the dump ONLY inside translated slots and the two checksum bytes - and no bank's first
     byte changed, because that byte is the bank id the engine reads when it opens the bank's text (see t_bank_headers)
  8. the menu screens, the battle vocabulary, the map screen's place names, the name-entry key codes and the title art
     are all in the build (each one is invisible to the guards above)
  9. the built ROM boots in the emulator and puts text on screen

    python -X utf8 tools/check.py
    python -X utf8 tools/check.py --fast     # skip the emulator boot
"""
import sys
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "script"))       # script/repoints.py: the relocate/re-point data table

# PyBoy 2.9.0 is vendored in work/pylibs (gitignored), not installed, so the boot guard has to pass it on. Without this
# the guard failed with a bare `from pyboy` traceback for anyone who did not export PYTHONPATH first - the documented
# `python -X utf8 tools/check.py` did not work as written.
PYLIBS = ROOT / "work" / "pylibs"

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402

FAILS = []


def check(name, fn):
    try:
        detail = fn()
    except Exception as exc:  # noqa: BLE001
        FAILS.append((name, str(exc)))
        print(f"FAIL {name}: {exc}")
    else:
        print(f"ok   {name}" + (f"  ({detail})" if detail else ""))


def t_rom():
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "check_rom.py")],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stdout.strip() or out.stderr.strip())
    return "sha1 matches"


def t_charmap():
    data = ins.ROM.read_bytes()
    bad = cs.selftest(data)
    if bad:
        raise RuntimeError(f"{len(bad)} self-test failures, first: {bad[0]}")
    return f"{len(cs.CHECKS)} strings"


def t_roundtrip():
    data = ins.ROM.read_bytes()
    buf = bytearray(data)
    ins.fix_checksum(buf)
    if bytes(buf) != data:
        diff = [i for i in range(len(data)) if buf[i] != data[i]]
        raise RuntimeError(f"checksum-only rebuild changed {len(diff)} bytes at {diff[:5]}")
    return "byte identical"


def t_roundtrip_strings():
    """Decode every fully-mapped string and re-encode it: same characters, same byte length, no failures."""
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "research" / "roundtrip.py")],
                         capture_output=True, text=True, cwd=str(ROOT / "tools" / "research"))
    if out.returncode != 0:
        raise RuntimeError((out.stdout or out.stderr).strip().splitlines()[-1][:200])
    summary = [ln for ln in out.stdout.splitlines() if ln.startswith("strings:")]
    return summary[0].strip() if summary else "ok"


def t_translations():
    data = ins.ROM.read_bytes()
    rows = ins.load_translations()
    if not rows:
        raise RuntimeError("script/translations.txt is empty")
    buf, report = ins.apply(data, rows, check_only=True)
    slack = sum(slot - used for _, slot, used, _ in report)
    worst = min(report, key=lambda r: r[1] - r[2])
    return f"{len(rows)} strings, {slack} bytes slack, tightest {worst[1] - worst[2]}"


def t_translation_overlaps():
    """Overlapping pointers must render the same bytes unless they are known menu body aliases."""
    data = ins.ROM.read_bytes()
    ins.validate_overlapping_writes(data, ins.load_translations())
    regression = [
        ("manual.txt:synthetic", 1, 0x00F8B9, None, "WANTS A READING"),
        ("translations.txt:synthetic", 2, 0x00F8BF, None, "WANTS SEE."),
    ]
    try:
        ins.validate_overlapping_writes(data, regression)
    except ins.InsertError as exc:
        if "conflicting translated overlap" not in str(exc):
            raise
    else:
        raise RuntimeError("conflicting interior-pointer translations were accepted")
    return "consistent suffixes and intentional SKL aliases pass; conflicting interior pointer is refused"


def t_only_translated_bytes():
    """A build must not touch anything outside the translated slots and the checksums."""
    data = ins.ROM.read_bytes()
    rows = ins.load_translations()
    buf, _ = ins.apply(data, rows)
    ins.fix_checksum(buf)
    allowed = set()
    for _, _, addr, _, _ in rows:
        _, length = ins.string_at(data, addr)
        allowed.update(range(addr, addr + length + 1))
    allowed.update({0x14D, 0x14E, 0x14F})
    changed = [i for i in range(len(data)) if data[i] != buf[i]]
    stray = [i for i in changed if i not in allowed]
    if stray:
        raise RuntimeError(f"{len(stray)} bytes changed outside translated slots, first {[hex(s) for s in stray[:5]]}")
    return f"{len(changed)} bytes changed, all inside slots/checksums"


def t_pointer_guard():

    """A pointer table must never be writable, even though the extract can contain it.

    This bug nearly shipped once: bank 71's records `LO HI BANK 00` decode to plausible kana, and the
    inserter's own "ROM matches the extract" rule would not have stopped a translation there because the extract was
    wrong in the same way. The guard therefore inspects the bytes. The test drives the real code path with a record we
    know is a pointer (`0x11C025` -> `0x4777CA` -> `0x11F7CA` = ãŸãŸã).
    """
    data = ins.ROM.read_bytes()
    addr = 0x11C025
    if not cs.is_pointer_record(addr, data[addr:addr + 3]):
        raise RuntimeError(f"{addr:#07X} is no longer detected as a pointer record - the guard is blind")
    row = ("check:pointer", 1, addr, None, "TEST")
    try:
        ins.apply(data, [row], check_only=True)
    except ins.InsertError as exc:
        msg = str(exc)
        # Two independent refusals are both correct: the pointer bank is out of TEXT_BANKS, so the address is not in
        # any extract; and if a pointer bank ever creeps back into the extract, the byte-level pointer check catches it.
        if "pointer record" in msg:
            return "refuses pointer records (byte check)"
        if "not in any extract" in msg:
            return "refuses pointer records (not in extract)"
        raise RuntimeError(f"rejected for the wrong reason: {msg}") from exc
    raise RuntimeError("a translation targeting a pointer record was accepted")


def t_name_field():
    """No menu glyph list may write into the party-name field at tiles 0xE0..0xEB.

    That field is not a scratch area: the pause panel prints the three party names there when the menu opens, and every
    later page (the party rows, the skill popup) COPIES those tiles instead of re-printing them. A glyph-list upload
    writes `base + slot` for every slot, so a list whose last slot lands at or past 0xE0 silently destroys the names for
    the rest of the menu session - that is exactly what the beta13 playtest saw: the items page's list ran to 0xEF and
    every page afterwards showed `BG` / `OFAC` instead of DIO / ML / KLUE (work/beta13/ss1..ss4, work/items3). The
    text still rendered, so no other guard could see it. This reads the slot count each screen really writes.
    """
    import menu
    FIRST, LAST = 0xE0, 0xEB
    bad = []
    for screen in menu.SCREENS:
        base = screen.get("base", 0x40)
        if "relocate" in screen:
            slots = len(screen["raw_glyphs"]) - 3          # the 3-byte `20 01 NN` prefix is not a slot
        else:
            slots = screen["glyph_slots"]
        lo, hi = base, base + slots - 1
        if lo <= LAST and hi >= FIRST:
            bad.append(f"{screen['name']}: tiles {lo:#04x}..{hi:#04x} covers the name field")
    if bad:
        raise RuntimeError(f"{len(bad)} glyph list(s) write the party-name field, first: {bad[0]}")
    return f"{len(menu.SCREENS)} screen(s) stay clear of tiles 0x{FIRST:02X}..0x{LAST:02X}"


def t_form_descriptions():
    """Every costume-form description must fill the encyclopedia page's 2x16 text field.

    That page prints the description into 32 glyph cells and clears nothing: the cells after the string keep whatever
    the previously viewed costume left there, so a shorter description shows the previous costume's tail as garbage
    (`START HERE。NE。` in the beta16 playfield). `tools/form_descriptions.py` pads every description to 32 cells; this
    reads them back out of the build through the same table and fails if any is short again (or if the table moved).
    """
    import form_descriptions
    dump = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    # the table itself may have been repointed, so read the entries from the BUILD; the count comes from the dump
    count = len(form_descriptions.entries(dump))
    rows = form_descriptions.entries(built, count)
    short = []
    for i, (_, off) in enumerate(rows):
        text = built[off:built.find(b"\x00", off)]
        if len(text) < form_descriptions.CELLS:
            short.append((off, len(text)))
    if short:
        raise RuntimeError(f"{len(short)} of {len(rows)} description(s) are under "
                           f"{form_descriptions.CELLS} cells, first {short[0][0]:#07x} ({short[0][1]} cells)")
    return f"{len(rows)} descriptions fill the field"


def t_item_names():
    """The short item names must be their full English words, not slot-forced abbreviations.

    The item-name slots are 3-8 bytes, which had forced `REDGM` / `APL` / `YELGM` into the list, the "GOT ..." message
    and the costume pages. `script/repoints.py`'s `ITEM_NAMES` moves the full names into bank 9's zero tail and repoints
    the item table at 0x253F8; this reads the table back out of the build and fails if any is still abbreviated.
    """
    import repoint
    import repoints
    dump = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    rows = repoint.read_ptr_table(dump, repoints.ITEMS_TABLE, repoints.BANK9_TAIL.bank)
    count = len(rows)
    built_rows = repoint.read_ptr_table(built, repoints.ITEMS_TABLE, repoints.BANK9_TAIL.bank)
    if len(built_rows) < count:
        raise RuntimeError(f"the build's item table has {len(built_rows)} names, the dump has {count}")
    bad = []
    for index, (expected_jp, english) in repoints.ITEM_NAMES.items():
        if index >= len(built_rows):
            raise RuntimeError(f"item {index} is past the end of the table")
        _, off, _raw = built_rows[index]
        got = built[off:built.find(b"\x00", off)].decode("ascii", "replace")
        if got != english:
            bad.append((index, got, english))
    if bad:
        raise RuntimeError(f"{len(bad)} item name(s) are not English, first: item {bad[0][0]} is {bad[0][1]!r}, "
                           f"expected {bad[0][2]!r}")
    import costume_names
    names = costume_names.plan(dump)
    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        image = menu_image(name)
        for rw in repoints.item_list_rewrites(dump, repoint.make_codec()):
            payload = bytearray(rw.payload)
            for at, data in names:      # costume_names.py re-points the costume rows of the same list table
                if rw.offset <= at < rw.offset + len(payload):
                    payload[at - rw.offset:at - rw.offset + len(data)] = data
            if not image.startswith(bytes(payload), rw.offset):
                raise RuntimeError(f"{name}: incorrect {rw.why} at {rw.offset:#x}")
        for index, (_, full) in repoints.ITEM_NAMES.items():
            slot = 0x27B00 + 2 * (82 + index)
            start = 0x20000 + int.from_bytes(image[slot:slot+2], "little")
            short = repoints.ITEM_SHORT.get(index, full)
            if len(short) > 8 or not image.startswith(ins.encode(short) + b"\0", start):
                raise RuntimeError(f"{name}: invalid compact label for {full}")
    return f"{len(repoints.ITEM_NAMES)} item names and compact labels"


def t_bank_headers():
    """The first byte of every bank must survive translation: it is the bank id, and the engine reads it.

    Eight extracted strings start at a bank base (`0xNN0000`), and in the dump every bank's first byte equals its own
    bank number - bank 29 starts `1d 03 d9 ...`. Those slots were translated from byte 0, so the build replaced the id
    (`0x1D` -> `0x03` for bank 29) and the game white-screened on **every** entry to the witch tower; restoring that one
    byte fixed it, while restoring the slot's trailing page break instead did not (work/hdrtest, three variants of the
    same 10-byte slot). The bank-40 bug in docs/status.md is the same defect, and the seven other clobbered bases
    (banks 25, 30, 32, 34, 36, 38, 39) are the same shape. Nothing else in the chain can see this: the bytes are inside
    translated slots, so guard 7 passes, and the text itself renders fine.
    """
    dump = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    if not built:
        raise RuntimeError("no build yet (run tools/build.py)")
    bad = []
    for bank in range(1, 128):
        base = bank * 0x4000
        if dump[base] != bank:
            bad.append(f"the dump's bank {bank} starts with {dump[base]:#04x}, not its bank number - the guard's "
                       f"premise is gone")
        if built[base] != dump[base]:
            bad.append(f"bank {bank} base {base:#07X} reads {built[base]:#04x}, the dump has {dump[base]:#04x}")
    if built[0] != dump[0]:
        bad.append(f"byte 0 reads {built[0]:#04x}, the dump has {dump[0]:#04x}")
    if bad:
        raise RuntimeError(f"{len(bad)} bank id byte(s) changed, first: {bad[0]}")
    return "128 bank ids intact"


def t_no_word_splits():
    """No translated page may break inside a word.

    The box is 2 lines of 16 and the engine breaks **after** writing the 16th glyph, so a word is cut only when the glyph
    before the boundary and the glyph after it are both non-spaces. `tools/page_check.py` measures this on the corpus;
    this pins it for the build, because the defect is invisible to every byte-level guard (the text encodes and fits
    perfectly) and can only be seen on screen.

    Note what this does *not* require: padding every line to 16. A page with a space at the boundary draws cleanly
    without padding, and fully padded pages cost bytes that full slots do not have - chasing those was a false trail
    (`page_check` now reports them separately, informationally).
    """
    import page_check as pc
    bad = []
    for name, lineno, addr, _, en in ins.load_translations():
        for n, page in enumerate(en.split("|"), 1):
            if pc.splits(page):
                bad.append(f"{addr:06X} page {n}: {page[:20]!r}")
    if bad:
        raise RuntimeError(f"{len(bad)} page(s) break inside a word, first: {bad[0]}")
    return "no page breaks inside a word"


def t_data_prefix():
    """The record bytes in front of a declared `DATA_PREFIX` string must still be the dump's.

    This is the chest crash (beta1..beta19). The run at `0x9AC0D` opens with an **18-byte length-prefixed record**
    (`2f` + 17 bytes) that merely decodes as kana, and the extractor started the string at the record's first byte. A
    translation therefore overwrote it, a graphics walker then read a `0x00` as a record length, and the copy routine at
    bank 0 `0x066F` treats a length of 0 as **65536 bytes** - so it ran off the end of the address space, through the
    stack and the MBC registers, and the CPU came back to `0x003A`. No other guard could see it: every byte written was
    inside the extracted slot and the text rendered correctly.

    Two conditions, both cheap: the declared record bytes equal the dump's, and no corpus row starts at the record (a
    row there would overwrite it again on the next build).
    """
    dump = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    if not built:
        raise RuntimeError("no build yet (run tools/build.py)")
    bad = []
    for addr, length in sorted(cs.DATA_PREFIX.items()):
        if built[addr:addr + length] != dump[addr:addr + length]:
            off = next(i for i in range(length) if built[addr + i] != dump[addr + i])
            bad.append(f"{addr:#07X} byte {addr + off:#07X} is {built[addr + off]:#04x}, "
                       f"the dump has {dump[addr + off]:#04x}")
    for row in ins.load_translations():
        if row[2] in cs.DATA_PREFIX:
            bad.append(f"{row[0]} translates the record start {row[2]:#07X}; the text begins at "
                       f"{row[2] + cs.DATA_PREFIX[row[2]]:#07X}")
    if bad:
        raise RuntimeError(f"{len(bad)} data-prefix problem(s), first: {bad[0]}")
    return f"{len(cs.DATA_PREFIX)} data prefix(es) intact"


def t_build_boots():
    """The main VWF build and the classic base must both boot to a text screen."""
    script = ROOT / "tools" / "research" / "verify_screen.py"
    out_dir = ROOT / "work" / "qa"
    out_dir.mkdir(parents=True, exist_ok=True)
    # The probe imports PyBoy from the vendored directory; put it on the child's path so `check.py` works on its own.
    env = os.environ.copy()
    if PYLIBS.is_dir():
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(PYLIBS), env.get("PYTHONPATH", "")]))
    for label, filename, out_name in (
            ("main VWF build", "topnd_en_vwf.gbc", "check_boot.png"),
            ("classic base", "topnd_en.gbc", "check_boot_classic.png")):
        rom = ROOT / "build" / filename
        if not rom.is_file():
            raise RuntimeError(f"no {label} yet (run tools/build.py)")
        out = out_dir / out_name
        result = subprocess.run([sys.executable, "-X", "utf8", str(script), "--rom", str(rom),
                                 "--presses", "0", "--out", str(out)], capture_output=True, text=True,
                                cwd=str(ROOT / "tools" / "research"), env=env)
        if result.returncode != 0:
            raise RuntimeError(f"{label}: {(result.stderr or result.stdout).strip()[:300]}")
        if "no text box" in result.stdout:
            raise RuntimeError(f"{label} booted but no text box appeared")
    return "main VWF build and classic base boot with text on screen"


def t_title_art():
    """The built ROM's title screen must draw the English subtitle box, not the Japanese one.

    The box is a graphics stream, not text (tools/title_art.py carries the format), so neither the translation nor the
    menu guards can see it: a build made without the title step silently reverts to `なりきりダンジョン`. This decodes the
    build's own record - the same way the game's loader does, from the record header and its prepass ring - and compares
    what it writes with the art the tool produces from the Japan dump. It also checks the record still decodes to exactly
    its 1792 output bytes, because the loader stops on the stream's length: a stream one byte long would run past its end.
    """
    import title_art
    dump = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    expected, _stream = title_art.build_stream(dump)
    got = title_art.current_art(built)
    if got != expected:
        diff = sum(1 for a, b in zip(got, expected) if a != b)
        raise RuntimeError(f"title box art differs in {diff} of {len(expected)} bytes "
                           f"- the build is missing the title_art step")
    # decode_record raises if the stream no longer stops at its own length, which is the other way this can break.
    title_art.decode_record(built)
    return f"{title_art.TEXT!r} box"


def t_title_screen():
    """The main build must load the English logo, tree and credit (tools/title_screen.py), and nothing Japanese."""
    import title_screen
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    try:
        changes = title_screen.verify(built, ins.ROM.read_bytes())
    except ValueError as error:
        raise RuntimeError(str(error)) from error
    return f"{len(title_screen.SITES)} loaders, {len(changes)} edits"


def t_battle_words():
    """The words over the party after a battle ("Level up!") must be the English ones (tools/battle_words.py)."""
    import battle_words
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    try:
        return f"{battle_words.verify(built, ins.ROM.read_bytes())} words"
    except ValueError as error:
        raise RuntimeError(str(error)) from error


def t_opening_credits():
    import opening_credits
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    try:
        opening_credits.verify(built, ins.ROM.read_bytes())
    except ValueError as error:
        raise RuntimeError(str(error)) from error
    return "16 standard, 16 alternate staff, 8 English roles and NAMCO"


def t_story_card():
    """The card after the opening credits ("And then... thirteen years went by...") must be English (tools/story_card.py)."""
    import story_card
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    try:
        return f"{story_card.verify(built, ins.ROM.read_bytes())} lines"
    except ValueError as error:
        raise RuntimeError(str(error)) from error


def t_menu_applied():
    """The built ROM must contain the menu-screen patch, not just the dialogue text.

    `build_classic.py` applies insert.py and then menu_patch.py in place. Reproducing both here catches the failure
    mode where a build is made by insert.py alone and every menu screen silently reverts to Japanese.
    """
    import menu_patch
    import build_classic as build_mod
    data = ins.ROM.read_bytes()
    rows = ins.load_translations()
    expected = bytearray(data)
    buf, _ = ins.apply(data, rows)
    expected[:] = buf
    # build.py also replaces the 。 glyph with a period and fixes the checksum last; reproduce both or the comparison
    # is off by those 16 bytes.
    expected[build_mod.PERIOD_GLYPH:build_mod.PERIOD_GLYPH + 16] = build_mod.PERIOD_NEW
    ins.fix_checksum(expected)
    for screen in menu_patch.menu.SCREENS:
        for offset, payload, _why in menu_patch.build_screen(screen):
            expected[offset:offset + len(payload)] = payload
    import label_patch
    label_patch.apply(expected)
    import shop_list
    shop_list.apply(expected)
    for offset, old, text, _why in menu_patch.menu.LITERALS:
        expected[offset:offset + len(old)] = bytes(ins.ENGLISH[ch] for ch in text)
    for offset, old, new, _why in menu_patch.menu.BYTES:
        expected[offset:offset + len(old)] = new
    import name_patch
    name_patch.apply(expected, data)
    import repoint
    import repoints
    repoint.apply(expected, data, repoints.plan(data, repoint.make_codec()))
    import costume_names
    costume_names.apply(expected, data)
    import quiz_answers
    quiz_answers.apply(expected)
    import title_art
    title_art.apply(expected, data)
    import form_descriptions
    form_descriptions.pad(expected, data)
    # The change menu's glyph list is uploaded by `LD HL,0x6AD4` at 0x21042. menu_patch's relocate ref must be the
    # operand (0x21043), not the opcode address: writing 0x21042 replaces the 0x21 and turns the upload into a CALL that
    # never runs, and the screen silently draws another page's tiles. The build recipe alone cannot see that (it matches
    # the recipe), so pin the instruction and the replaced list here.
    if bytes(expected[0x21042:0x21045]) != b"\x21\xd4\x6a":
        raise RuntimeError("change menu list upload is not LD HL,0x6AD4 at 0x21042")
    if bytes(expected[0x12AD4:0x12AD8]) != b"\x20\x01\x83\x41":
        raise RuntimeError("change menu glyph list at 0x12AD4 is not the English alphabet")
    if bytes(expected[0x4DD1:0x4DDB]) != b"\x49\x53\x20\xa2\x05\xe8\xfd\xa3\x20\x00":
        raise RuntimeError("personality-change template at 0x4DD1 is not English")
    if bytes(expected[0x2D603:0x2D607]) != b"\x49\x54\x45\x4d":
        raise RuntimeError("battle-result title list at 0x2D603 is not ITEM")
    if bytes(expected[0x06E4:0x06E7]) != b"\xc3\x40\x3f":
        raise RuntimeError("girl-face copy at 0x06E4 is not hooked")
    if bytes(expected[0x3F40:0x3F40 + 63]) != bytes.fromhex("7cfe7ec2763f7dfe30c2763f7afe82c2763f7bfe40c2763fcd0c0721f07e114082014000cd730621707e118082014001cd7306c31907cd0c07cd7306c31907"):
        raise RuntimeError("girl-face hook at 0x3F40 is missing or changed")
    if bytes(expected[0x11989:0x11992]) != b"\x08\xda\xdb\xda\xaf\xdf\xdf\xdf\xdf":
        raise RuntimeError("empty item list run at 0x11989 is not NONE")
    if bytes(expected[0x11468:0x11476]) != bytes.fromhex("0d b8 c2 b4 bd b1 bf b7 ba b8 c1 b9 b8 bb"):
        raise RuntimeError("title link trade option must read TRADE OUTFITS")
    if bytes(expected[0x11476:0x11481]) != bytes.fromhex("0abc c2 b9 b0 b8 bf b6 c0 b4 c2"):
        raise RuntimeError("title print option at 0x11476 is not the complete PRINT CHAR label")
    import quest_memo
    quest_memo.apply(expected, ins.encode, ins.ROM.read_bytes())
    import tactics
    tactics.apply(expected, ins.encode)
    import packed_labels
    packed_labels.apply(expected, ins.encode)
    ins.fix_checksum(expected)
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    if bytes(expected) != built:
        bad = [i for i in range(len(built)) if expected[i] != built[i]]
        raise RuntimeError(f"build differs from insert+menu in {len(bad)} bytes, first {[hex(b) for b in bad[:5]]}")
    return f"{len(menu_patch.menu.SCREENS)} menu screen(s) present"


def t_battle_names():
    """The battle vocabulary must be in the build, decoded through each record the way the game reads it.

    Bank 71's names are in no text extract (D9), so neither the translation nor the menu guard can see them: a build
    made without the name_patch step silently shows Japanese in every battle, and a half-applied repoint would only
    surface there too. This walks all 858 records and follows each 24-bit pointer to the string it now names.
    """
    import name_patch
    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        built = menu_image(name)
        result = name_patch.verify(built)
        for skill, label in ((39, b"WAR CRY "), (41, b"FOCUS   "), (42, b"CHI HEAL"),
                             (47, b"FIRESHOT"), (48, b"ICE SHOT"), (201, b"DASH ATK")):
            at = name_patch.SKILL_LIST + 9 * skill
            if built[at:at+9] != label + b"\0":
                raise RuntimeError(f"{name}: wrong skill picker label at ID {skill}")
    return result


def t_name_keys():
    """The name-entry keyboard must store ASCII, not the kana it shipped with.

    Turning the keys into Latin letters only repointed the glyph list; the byte a key *stores* comes from a separate kana
    list read by the handler at bank 8 0x2336E (docs/re/name-entry.md), so the Latin keyboard was cosmetic and typed names
    came out as kana - in the field, in the save and in every later use of the name. menu.py patches both copies of those
    key-code rows; this reads them back out of the build and fails if any row is still kana, or is not the ASCII its own
    label says it should be.
    """
    import menu
    dump = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    rows = getattr(menu, "_NAME_KEY_ROWS", None)
    if not rows:
        raise RuntimeError("script/menu.py has no _NAME_KEY_ROWS - the guard is blind")
    bad = []
    for at, kana, ascii_codes, label in rows:
        for off in (at, at + 0x91):
            if built[off:off + 5] != bytes.fromhex(ascii_codes):
                bad.append(f"{label} at {off:#07X} reads {built[off:off + 5].hex(' ')}, "
                           f"expected {ascii_codes}")
            if dump[off:off + 5] != bytes.fromhex(kana):
                bad.append(f"{label} at {off:#07X}: the dump no longer holds {kana}")
    for at, kana in menu._BLANK_KEYS:            # the invisible third column, up to the MODE and DONE codes
        for off in (at, at + 0x91):
            if built[off:off + 15] != b" " * 13 + b"\x01\x02":
                bad.append(f"hidden keys at {off:#07X} read {built[off:off + 15].hex(' ')}")
    if bad:
        raise RuntimeError(f"{len(bad)} key-code row(s) are wrong, first: {bad[0]}")
    return f"{len(rows) * 2} key rows store ASCII, hidden keys type a space"


def t_name_mode_page():
    """Both keyboard pages must draw the same letters.

    The name screen has two 50-key pages that share one glyph list by halves, and beta5 moved that list to base 0xB0 and
    repointed only page 1's runs - so pressing MODE drew stale tiles (the black blocks the player reported). This reads
    the list back out of the build and compares the glyph each page's cell addresses, key by key, so a half-filled list
    or a list whose base has drifted fails here instead of shipping.
    """
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    at = 0x13B40
    prefix = built[at:at + 3]
    base = (prefix[0] + prefix[2]) & 0xFF
    if base != 0x67:
        raise RuntimeError(f"the name-entry list's base tile is {base:#04x}, expected 0x67 (both halves)")
    end = built.find(b"\x00", at + 3)
    codes = built[at + 3:end]

    pages = []
    for runs_at in (0x11F15, 0x11EA7):        # page 1 (default) and page 2 (MODE), same row order
        rows = []
        for k in range(10):
            off = runs_at + k * 6
            rows.append(list(built[off + 1:off + 1 + built[off]]))
        pages.append(rows)

    bad = []
    for r in range(10):
        for c in range(5):
            t1, t2 = pages[0][r][c], pages[1][r][c]
            if t1 == 0 or t2 == 0:
                continue                          # both render blank; the engine leaves one cell unfilled
            i1, i2 = t1 - base, t2 - base
            if not (0 <= i1 < len(codes) and 0 <= i2 < len(codes)):
                bad.append(f"row {r} cell {c}: tile {t1:02X}/{t2:02X} is outside the list")
                continue
            if codes[i1] != codes[i2]:
                bad.append(f"row {r} cell {c}: page 1 draws {cs.CMAP.get(codes[i1], '?')!r}, "
                           f"the MODE page draws {cs.CMAP.get(codes[i2], '?')!r}")
    if bad:
        raise RuntimeError(f"{len(bad)} keyboard cell(s) disagree, first: {bad[0]}")
    return f"both pages draw the same 50 keys ({len(codes)} slots, base {base:#04x})"


# The banner block holds two box shapes. Entry boxes (walking into a village, shop or house) are one line of 16 glyphs;
# NPC dialogue uses the normal two-line box. See `t_banner_pages` for why a page over the limit is a visible defect.
ENTRY_LINE = 16
NPC_LINE = 32

# The "examine" messages are too short to carry a box-setup prefix, so they are named here rather than detected.
EXAMINE_MESSAGES = {
    0x08E86B,   # THIS IS EUCLID VILLAGE. / …
    0x08E90D,   # K FOR KIKI
    0x08E919,   # A WELL
    0x08E929,   # WELCOME
    0x08E93A,   # A DESK
    0x08E942,   # NEVER OPEN OTHER DRAWERS
    0x08E9A4,   # SLEEPY?
    0x08E9AC,   # A SACK. VARIOUS.
    0x08E9BE,   # A POUCH
}


def t_banner_pages():
    """Two box shapes share the banner block, so two rules: entry boxes are ONE line, NPC dialogue is TWO.

    * **Entry / sign strings** are the box that appears when you walk into a village, shop or house, plus the "examine"
      messages. It is one line of 16 glyphs; a longer page wraps and the box shows only its tail - the village intro came
      out as `VILLAGE.` because its first page was 24 glyphs. Their pages must stay within `ENTRY_LINE`.
    * **Townsperson strings** are ordinary NPC dialogue in the normal two-line box, so their pages may use
      `NPC_LINE = 2 * 16` glyphs and keep the translator batch's own pagination (no need to chop them into 16s, which
      cost the play-test unnecessary A presses).

    A string counts as an entry box when its English opens with the `{03D9}` box-setup control, and the examine messages
    are listed by address because they are too short to carry a prefix.
    """
    import page_check

    def glyphs(text: str) -> int:
        n, pos = 0, 0
        while pos < len(text):
            m = page_check.TOKEN.match(text, pos)
            pos = m.end() if m else pos + 1
            n += 1
        return n

    bad = []
    for _name, _line, addr, _jp, en in ins.load_translations():
        if not 0x08E800 <= addr < 0x08EC00:
            continue
        entry = en.startswith('{03D9}') or addr in EXAMINE_MESSAGES
        limit = ENTRY_LINE if entry else NPC_LINE
        for i, page in enumerate(en.split('|'), 1):
            n = glyphs(page)
            if n > limit:
                kind = 'entry' if entry else 'npc'
                bad.append(f'{addr:#06X} ({kind}) page {i} has {n} glyphs, limit {limit}')
    if bad:
        raise RuntimeError(f'{len(bad)} banner page(s) too long, first: {bad[0]}')
    return f'entry <= {ENTRY_LINE} glyphs, npc <= {NPC_LINE}'


def t_glyph_labels():
    """The shop and possession labels must draw English, decoded the way their screen reads them.

    These labels are glyph runs indexing a glyph list: the run's tiles are `base + slot`, and the slot holds a character
    code. `tools/label_patch.py` moves each label into slots nothing else addresses and repoints its tiles, so decoding
    through the list base the screen uploads is exactly what the player sees. A build made without that step shows the
    Japanese labels again, and no other guard would notice.
    """
    import label_patch
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    out = []
    for label, run, lst, base, slots, english, _expect in label_patch.LABELS:
        count = built[run]
        tiles = built[run + 1:run + 1 + count]
        text = ''.join(cs.CMAP.get(built[lst + 3 + (tile - base)], '?') for tile in tiles)
        if text != english:
            raise RuntimeError(f'{label}: draws {text!r}, expected {english!r}')
        out.append(english)
    return ' '.join(out)


def t_shop_labels():
    """Every run in the shop's glyph list must draw English, decoded the way its screen reads it.

    Include the quantity controls and count label, which share tiles with category names.
    """
    import shop_list
    for name in ('topnd_en.gbc', 'topnd_en_vwf.gbc'):
        labels = shop_list.verify(menu_image(name))
    return ', '.join(text.strip() for text in labels.values())


# The battle item window's left panel is 8 cells wide. These effect labels are text strings with a
# `0x01` line break in Japanese; the translation must keep the break, or the one-line English runs under
# the item list (the reported Beta18 bug). Each line must also fit the 8-cell panel.
BATTLE_EFFECT_LABELS = {
    0x13E0F0: ("HP", "HEALED"),
    0x13E0FB: ("TP", "HEALED"),
    0x13E106: ("HP/TP", "HEAL"),
    0x13E111: ("CURES", "KO"),
    0x13E11C: ("STATUS", "FIX"),
    0x13E12D: ("TP", "SINGLE"),
    0x13E137: ("TP", "ALL"),
    0x13E155: ("TP", "ENEMY"),
    0x13E15F: ("TP", "FOES"),
    0x13E169: ("TP", "NEARBY"),
    0x13E173: ("TP", "FAR"),
}


def t_battle_effects():
    """The battle item effect labels must keep their line break and fit the 8-cell panel."""
    rows = {r[2]: r[4] for r in ins.load_translations()}
    bad = []
    for addr, lines in BATTLE_EFFECT_LABELS.items():
        en = rows.get(addr)
        if en is None:
            bad.append(f"{addr:#07X} missing")
            continue
        parts = en.split("{01}")
        if parts != list(lines):
            bad.append(f"{addr:#07X} is {parts!r}, expected {list(lines)!r}")
            continue
        if any(len(part) > 8 for part in parts):
            bad.append(f"{addr:#07X} has a line over 8 cells: {parts!r}")
    if bad:
        raise RuntimeError("; ".join(bad[:4]))
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    for slot in range(0x13AB27, 0x13AB5F, 4):
        ptr = int.from_bytes(built[slot:slot+2], "little")
        start = 0x138000 + ptr
        label = built[start:start+14]
        if (built[slot+2:slot+4] != b"\x4f\0" or not 0x4000 <= ptr <= 0x7ff2
                or label[6] != 1 or label[13]
                or not all(32 <= ch <= 126 for ch in label[:6] + label[7:13])):
            raise RuntimeError(f"Battle item effect at {slot:#x} must redraw two six-cell rows")
    return f"{len(BATTLE_EFFECT_LABELS)} effect labels and 14 padded item slots"


def t_remaining_ui_runs():
    """Decode menu labels against the actual uploaded alphabets."""
    import menu
    import charmap_solved as cs
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()

    def decode(run, lst, base):
        count = built[run]
        return "".join(cs.CMAP.get(built[lst + 3 + (tile - base)], "?")
                       for tile in built[run + 1:run + 1 + count])

    by_name = {screen["name"]: screen for screen in menu.SCREENS}
    order = by_name["order/possession panel (order made)"]
    druaga = by_name["Druaga floor banner panel"]
    checks = [
        ("form panel B ONLY", 0x125F3, 0x12607, 0x8D, "B ONLY"),
        ("form panel G ONLY", 0x125FD, 0x12607, 0x8D, "G ONLY"),
        ("first material", 0x12507, 0x12607, 0x8D, "FIRST COSTUME"),
        ("second material", 0x12516, 0x12607, 0x8D, "SECOND COSTUME"),
        ("tailor result", 0x12529, 0x12607, 0x8D, "WHAT TO MAKE?"),
        ("tailor confirmation", 0x12560, 0x12607, 0x8D, "YES"),
        ("tailor decline", 0x12564, 0x12607, 0x8D, "NO"),
        ("order made CUSTOM", 0x11894, order["relocate"][0], order["base"], "CUSTOM"),
        ("equipment ACCESS label", 0x11894, 0x13C80, 0x8D, "ACCESS"),
        ("equipment NOTHING line", 0x118BB, 0x13C80, 0x8D, "NONE"),
        ("equipment stat ATK", 0x118A2, 0x13C80, 0x8D, "ATK"),
        ("equipment stat DEF", 0x118A7, 0x13C80, 0x8D, "DEF"),
        ("equipment stat INT", 0x118AC, 0x13C80, 0x8D, "INT"),
        ("equipment stat AGI", 0x118B1, 0x13C80, 0x8D, "AGI"),
        ("tailor history", 0x12B71, order["relocate"][0], order["base"], "NO ORDERS YET"),
        ("tailor unavailable", 0x12B83, order["relocate"][0], order["base"], "CANNOT ORDER"),
        ("Druaga NOTHING", 0x12D69, druaga["relocate"][0], druaga["base"], "NOTHING"),
        ("Druaga FLOOR", 0x13D80, druaga["relocate"][0], druaga["base"], "FLOOR"),
    ]
    skills = menu.SKILLS_PAGE
    for run, label in [(0x11744, 'ONE'), (0x11749, 'ALL'), (0x1175E, 'UNSET')]:
        checks.append((f'skill {label}', run, skills['relocate'][0], skills['base'], label))
    bad = []
    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        image = menu_image(name)
        # Decode the five live Scout Orb rows, including the original cursor order.
        for row, text in enumerate(("BATTLE", "FREQUENCY?", "LOW", "MID", "HIGH")):
            pos = 0x2989E + 5 * row
            bank, lo, hi, y, x = image[pos:pos + 5]
            addr = bank * 0x4000 + hi * 256 + lo - 0x4000
            if (bank != 2 or y != (1, 3, 5, 6, 7)[row] or x != (2 if row < 2 else 3)
                    or x + len(text) >= image[0x2989C]
                    or not image.startswith(ins.encode(text) + b"\0", addr)):
                bad.append(f"{name}: Scout Orb row {row} must show {text}")
        for number, address in enumerate((0xB7D7, 0xB7F9, 0xB81F, 0xB83D), 1):
            for offset in (0, 0x16D):
                if image[address+offset:address+offset+9] != f"ERROR {number:02d}\0".encode("ascii"):
                    bad.append(f"{name}: printer error {number} has an untranslated heading")
        for address, expected in ((0x127A8, "ONE USE ONLY."), (0x127B7, "TO KEEP IT"),
                                  (0x127C3, "SAVE AT A"), (0x127D4, "MEMORY STONE.")):
            cells = image[address + 1:address + 1 + image[address]]
            actual = "".join(cs.CMAP.get(image[0x127F4 + tile - 0x20], "?") for tile in cells)
            # The English font uses the original Japanese stop slot for a period.
            if actual.rstrip().replace("。", ".") != expected:
                bad.append(f"{name}: suspend message at {address:#x} reads {actual!r}")
        if image[0x30985:0x30989] != bytes.fromhex("3e 82 06 07"):
            bad.append(f"{name}: costume preview must show seven tiles starting at 82")
        if image[0x4EC3:0x4ECF] != b"TO \x04\xd9\0TO \x04\xda\0":
            bad.append(f"{name}: tailor child selectors changed")
        tiles = image[0x125D5:0x125E7]
        line = bytes(image[0x1260A + tile - 0x8D] for tile in tiles)
        if line != b"STILL NEED     EXP":
            bad.append(f"{name}: tailor experience amount needs two digits and surrounding spaces")
    if built[0x12B6C:0x12B71] != bytes.fromhex("04 92 93 94 1f") or built[0x13C50:0x13C53] != b"GOT":
        bad.append("tailor possession count must draw GOT and the separator")
    if built[0x118B6:0x118BB] != bytes.fromhex("04 94 B6 BC 1F"):
        bad.append("equipment accessory possession count must draw GOT and the separator")
    for label, run, lst, base, want in checks:
        got = decode(run, lst, base).strip()
        if got != want:
            bad.append(f"{label}: {got!r}, expected {want!r}")
    for site, want, why in [(0x36BF9, bytes.fromhex("4D 7C"), "order list"),
                            (0x36B09, bytes.fromhex("80 7D"), "Druaga floor run")]:
        if built[site:site + 2] != want:
            bad.append(f"{why} pointer at {site:#07X} is {built[site:site + 2].hex(' ')}, expected {want.hex(' ')}")
    if bad:
        raise RuntimeError("; ".join(bad[:4]))
    return f"{len(checks)} UI run(s) draw English"


def t_ltphe_header():
    """The battle item page must skip the stale five-tile LTPHE header row."""
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    checks = [
        (0x483E, bytes.fromhex("CD A3 20"), "page copy call"),
        (0x4843, bytes.fromhex("CD D0 20"), "0E16 copy call"),
        (0x20A3, bytes.fromhex("7C FE C3 20 22"), "cave 0673"),
        (0x20D0, bytes.fromhex("7C FE C3 20 22"), "cave 0E16"),
    ]
    bad = []
    for site, want, why in checks:
        got = built[site:site + len(want)]
        if got != want:
            bad.append(f"{why} at {site:#07X} is {got.hex(' ')}, expected {want.hex(' ')}")
    if bad:
        raise RuntimeError("; ".join(bad))
    return "battle item header row is skipped"


ROW14_CAVE = bytes.fromhex(
    "3E 42 21 61 76 11 D0 88 01 60 00 CD DD 09 "
    "3E 42 21 61 76 11 30 89 01 60 00 CD DD 09 "
    "3E 42 21 61 76 11 90 89 01 40 00 CD DD 09 "
    "21 27 5E C9 00 00"
)


def t_encyclopedia_row14():
    """The change-menu blank tile and the encyclopedia's stale row 14 must be cleared.

    Tile 0x00 is the empty cell on the change menu list, detail and encyclopedia. Its source tile at
    file 0xAA3AB is blanked, so the page's own upload writes a blank tile. The page entry copies
    a zero run over tiles 0x8D..0x9C (VRAM 0x88D0..0x89CF), which is the row the page never writes,
    then returns with RET to 0x4A03 (a JP there left a return address on the stack and re-ran the
    page entry with clobbered registers, overwriting the CHG-list name and frame tiles).
    """
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    bad = []
    if built[0x10A00:0x10A03] != bytes.fromhex("CD 61 00"):
        bad.append(f"page entry is {built[0x10A00:0x10A03].hex(' ')}, expected CD 61 00")
    if built[0x61:0x61 + len(ROW14_CAVE)] != ROW14_CAVE:
        bad.append("row-14 cave at 0x61 is missing or changed")
    if built[0xAA3AB:0xAA3AB + 16] != bytes(16):
        bad.append("tile-00 source at 0xAA3AB is not blank")
    zero = built[0x13661:0x136C1]
    if zero != bytes(len(zero)):
        bad.append(f"zero source 0x13661 holds {zero[:8].hex(' ')}..., expected 96 zero bytes")
    if bad:
        raise RuntimeError("; ".join(bad))
    return "tile 00 source is blank and encyclopedia row 14 is cleared"


STATUS_CAVE = bytes.fromhex(
    "3E 42 21 20 79 11 00 90 01 10 00 CD DD 09 "
    "00 00 00 00 00 00 00 00 00 00 00 00 00 00 "       # not tile 02, the cursor arrow (D67)
    "21 40 79 11 B0 8F 01 30 00 2A 12 13 0B "
    "78 B1 20 F8 CD 27 5B C3 BD 54"
)
STATUS_HPT = bytes.fromhex(
    "00 00 62 62 62 62 62 62 7E 7E 62 62 62 62 62 62 "
    "00 00 FC FC 66 66 66 66 64 64 78 78 60 60 F0 F0 "
    "00 00 7E 7E D8 D8 18 18 18 18 18 18 18 18 10 10"
)


def t_status_blank():
    """The status-detail page's empty cells must be a blank tile, not the pause menu's glyph; the cursor arrow must stay."""
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    bad = []
    main_build = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    if main_build[0x338C6:0x338C6 + len(STATUS_CAVE)] != STATUS_CAVE:
        bad.append("status cave at 0x338C6 is missing or changed in the main build")
    if built[0x314BA:0x314BD] != bytes.fromhex("CD C6 78"):
        bad.append(f"status entry is {built[0x314BA:0x314BD].hex(' ')}, expected CD C6 78")
    if built[0x338C6:0x338C6 + len(STATUS_CAVE)] != STATUS_CAVE:
        bad.append("status cave at 0x338C6 is missing or changed")
    if built[0x33940:0x33940 + len(STATUS_HPT)] != STATUS_HPT:
        bad.append("status H/P/T tile data at 0x33940 is missing or changed")
    zero = built[0x33920:0x33930]
    if zero != bytes(len(zero)):
        bad.append(f"zero source 0x33920 holds {zero.hex(' ')}, expected 16 zero bytes")
    if bad:
        raise RuntimeError("; ".join(bad))
    return "status page blanks tile 00 and restores H/P/T before it draws"


CURSOR_CAVE = bytes.fromhex(
    "F5 E5 D5 C5 FA 20 98 FE 0E 20 35 FA 22 98 FE 50 28 11 "
    "FE AA 28 02 18 28 "
    "00 00 00 00 00 00 00 00 00 00 00 "
    "FA C5 D1 5F FA C6 D1 57 7A D6 98 FE 04 30 03 3E 02 12 "
    "21 D0 3F 11 20 90 06 10 CD C6 3F "
    "C1 D1 E1 F1 C3 D6 C8 "
    "2A 12 13 05 20 FA C9"
)
CURSOR_ARROW = bytes.fromhex("00 00 C0 C0 F0 F0 FC FC FF FF FC FC F0 F0 C0 C0")


def t_cursor_restore():
    """The pause-menu and CHG-list cursor arrow must survive the status/info pages.

    The arrow is tile 02 (VRAM 0x9020) and the menu does not load it again. The VBlank cave restores the tile and
    repaints the cursor cell whenever the SKILL or CHG column of the 2 MiB build is on screen. The main build has
    other labels, so there the status page must not blank the tile: see t_status_blank (D67).
    """
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    bad = []
    if built[0x0040:0x0043] != bytes.fromhex("C3 7F 3F"):
        bad.append(f"VBlank vector is {built[0x0040:0x0043].hex(' ')}, expected C3 7F 3F")
    if built[0x3F7F:0x3F7F + len(CURSOR_CAVE)] != CURSOR_CAVE:
        bad.append("cursor VBlank cave at 0x3F7F is missing or changed")
    if built[0x3FD0:0x3FD0 + len(CURSOR_ARROW)] != CURSOR_ARROW:
        bad.append("cursor arrow tile at 0x3FD0 is missing or changed")
    if bad:
        raise RuntimeError("; ".join(bad))
    return "pause-menu and CHG-list cursor are restored every VBlank"


TRIAL_ROOMS = [
    (0x069902, "{03D9}WISH RM"),
    (0x06990D, "{03D9}INSULATE"),
    (0x069918, "{03D9}CARELESS"),
    (0x069923, "{03D9}MIRROR"),
    (0x06CA52, "{03D9}FORTUNE"),
    (0x073603, "{03D9}FLATTERY"),
]


def t_trial_rooms():
    """The six named trial rooms in Chaos Cave must be English.

    They are room labels, not dialogue: the prose gate never extracted them, so they were the last pure
    Japanese prose in the game after Beta24. Their slots are 10/11 bytes; the {03D9} box control takes two.
    """
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    bad = []
    for addr, en in TRIAL_ROOMS:
        want = ins.encode(en)
        got = built[addr:addr + len(want)]
        if got != want:
            bad.append(f"{addr:#07X} is {got!r}, expected {want!r}")
    if bad:
        raise RuntimeError("; ".join(bad))
    return f"{len(TRIAL_ROOMS)} trial-room labels are English"


def t_map_names():
    """The map screen's place names must be English, followed the way the game addresses them.

    The banner is not a glyph list and not a dialogue string: the map's own record holds a three-byte pointer to a code
    string in bank 1 (`script/repoints.py` carries the table, `tools/repoint.py` the engine). Six of the names had to be
    relocated into bank 1's free tail, so a build made without this step - or one with a half-rewritten pointer -
    silently shows Japanese on the world map, and nothing else in the chain would notice.
    """
    import repoint
    import repoints
    dump = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    try:
        plan = repoints.plan(dump, repoint.make_codec())
        result = repoint.verify(built, dump, plan)
        production = menu_image("topnd_en_vwf.gbc")
        repoint.verify(production, dump, plan)
        return result
    except repoint.RepointError as exc:
        raise RuntimeError(str(exc))


def t_map_floor():
    """The dungeon map's floor line must read English, not "<n>かい / <total>".

    The line is not a dialogue string: five fixed tile runs at 0x666A are stamped onto the map row, and the tiles they
    use (0x38..0x41) are filled from the 10 font codes at 0x6680. Both blocks are rewritten by `script/repoints.py`;
    losing either half shows kana or blank boxes, so this pins the coupled pair in the base build.
    """
    import repoints
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    runs = built[0x3266A:0x3266A + len(repoints.MAP_FLOOR_RUNS)]
    if runs != repoints.MAP_FLOOR_RUNS:
        raise RuntimeError(f"0x3266A is {runs.hex(' ')}, expected {repoints.MAP_FLOOR_RUNS.hex(' ')}")
    glyphs = built[0x32680:0x32680 + len(repoints.MAP_FLOOR_GLYPHS)]
    if glyphs != repoints.MAP_FLOOR_GLYPHS:
        raise RuntimeError(f"0x32680 is {glyphs.hex(' ')}, expected {repoints.MAP_FLOOR_GLYPHS.hex(' ')}")
    if not all(0x41 <= code <= 0x5A for code in glyphs):
        raise RuntimeError(f"the floor glyphs are not all capital letters: {glyphs.hex(' ')}")
    # No run may address a slot outside 0x38..0x41 (the table's 10 tiles) or a blank (0x00).
    i = 0
    while i < len(runs):
        count = runs[i]
        if not 1 <= count <= 8 or i + 1 + count > len(runs):
            raise RuntimeError(f"run at {0x666A + i:#06X} has a bad length {count}")
        for tile in runs[i + 1:i + 1 + count]:
            if tile not in (0x00, *range(0x38, 0x42)):
                raise RuntimeError(f"run at {0x666A + i:#06X} uses tile {tile:#04X} outside 0x38..0x41")
        i += 1 + count
    return "ENTR / F / B / ARE / FLR runs and their glyphs"


# A duplicate that is data, not text. 0x06D163 is the five-byte graphics/data prefix in front of the Bifrost
# banner; it merely decodes as kana, and the banner that follows it is translated separately.
DUPLICATE_WAIVE = {0x06D163}


def t_duplicate_text():
    """A Japanese string must not survive in a second copy the corpus already translated.

    The extractor gates banks 26/27/28/35/42 on prose markers, so a casual line or a room banner without a
    verb ending was skipped even when the same bytes were already translated elsewhere. That is how the
    dungeon ENTRY/PREP/FINAL banners and nine DRESS/REST room names stayed Japanese through Beta15. This guard
    compares every corpus string's bytes against the rest of the text regions, so the next such copy fails
    here rather than in a play-test screenshot.
    """
    dump = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    rows = ins.load_translations()
    corpus = {r[2] for r in rows}
    index = {}
    for name, _line, addr, _jp, en in rows:
        end = dump.find(b"\x00", addr)
        if end < 0 or end - addr < 6:
            continue
        key = dump[addr:end]
        text = cs.decode(key, 0)
        kana = sum(1 for ch in text if "\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff")
        if kana >= 4:
            index.setdefault(key, (addr, en, text))
    bad = []
    for key, (origin, en, text) in index.items():
        pos = 0
        while True:
            i = dump.find(key, pos)
            if i < 0:
                break
            pos = i + 1
            if i in corpus or i in DUPLICATE_WAIVE:
                continue
            if i and dump[i - 1] != 0x00:
                continue
            if dump[i + len(key)] != 0x00:
                continue
            if not cs.in_text_region(i) or i // 0x4000 not in cs.TEXT_BANKS:
                continue
            if built[i:i + len(key)] != key:
                continue
            bad.append(f"{i:#07X} still has {text[:40]!r} (translated at {origin:#07X}, {en[:40]!r})")
    if bad:
        raise RuntimeError("; ".join(bad[:5]))
    return f"{len(index)} corpus string(s) have no untranslated copy"


def t_baseline_menu():
    """The unsafe Beta26/B-return menu changes must not come back.

    Beta31 keeps Beta24's navigation and the three screen-specific rescue patches (row 14 at 0x10A00,
    the costume-info tile source at 0xAA3AB, and the status page at 0x314BA). The Beta26 list-entry
    caves and every attempted B-return/copy cave were navigation changes and stay out.
    """
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    bad = []
    unsafe = [
        (0x35A15, bytes.fromhex("3E 01"), "change-menu list entry"),
        (0x35A7D, bytes.fromhex("CD 5C 61"), "change-menu list blit call"),
        (0x10A57, bytes.fromhex("CD 43 51"), "costume-info B branch"),
        (0x0673, bytes.fromhex("0B 04 0C"), "map copy entry"),
    ]
    for addr, want, why in unsafe:
        got = built[addr:addr + len(want)]
        if got != want:
            bad.append(f"{why} at {addr:#07X} is {got.hex(' ')}, expected {want.hex(' ')}")
    if built[0x37625:0x37640] != bytes(0x1B):
        bad.append("the Beta26 bank-13 list cave area is no longer zero")
    if built[0x3F3B:0x3F40] != bytes(5):
        bad.append("the unused gap before the girl-face cave is no longer zero")
    if built[0x3F40] != 0x7C:
        bad.append("girl-face hook at 0x3F40 is not intact")
    if bad:
        raise RuntimeError("; ".join(bad))
    return "unsafe Beta26/B-return menu changes are absent"


def t_costume_name_block():
    """The info page must use its native glyph upload and keep the selected-name sources intact.

    The page entry's row-14 cave now returns with RET (see t_encyclopedia_row14), so the page runs
    once and its native glyph upload no longer overwrites the CHG-list name tiles E0..E7. The old
    redirect shim and border-copy workaround are gone.
    """
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    if built[0x0995:0x0998] != bytes.fromhex("CD DD 09"):
        raise RuntimeError("font upload call is not the native CALL 09DD")
    if built[0x3F1F:0x3F1F + 26] != bytes(26):
        raise RuntimeError("old name-shim area at 0x3F1F is not clear")
    if built[0xAA0FB:0xAA13B] != bytes.fromhex(
            "00 00 00 00 70 70 02 02 72 72 04 04 08 08 70 70 "
            "00 00 FC FC 04 04 08 08 10 10 30 30 48 48 84 84 "
            "00 00 40 40 FE FE 42 42 44 44 40 40 40 40 3E 3E "
            "00 00 84 84 44 44 44 44 04 04 08 08 10 10 60 60"):
        raise RuntimeError("selected-name glyph source was changed")
    if built[0xAA13B:0xAA17B] != bytes.fromhex(
            "00 00 7C 7C 44 44 64 64 9C 9C 04 04 08 08 70 70 "
            "00 00 18 18 70 70 10 10 FC FC 10 10 20 20 C0 C0 "
            "00 00 A2 A2 52 52 52 52 04 04 08 08 10 10 60 60 "
            "00 00 7C 7C 00 00 FE FE 10 10 10 10 20 20 C0 C0"):
        raise RuntimeError("selected-name glyph source at 0xAA13B was changed")
    return "costume-info uses its native glyph upload; selected-name sources intact"


def t_status_name_field():
    """The status glyph list must stop before the pause menu's party-name tiles 0xDB..0xDF.

    The list is 82 glyphs from base 0x89, so it ends at tile 0xDA and its terminator is at
    0x13D00 + 85. The P/space/R/M glyphs were moved to 0xA3..0xA6; the EXP run proves the remap.
    """
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    bad = []
    if built[0x13D00 + 85] != 0:
        bad.append(f"status list still runs past 0xDA: byte at 0x13D55 is {built[0x13D55]:#04x}")
    if built[0x11C77:0x11C7B] != bytes.fromhex("03 D3 D4 A3"):
        bad.append(f"EXP run is {built[0x11C77:0x11C7B].hex(' ')}, expected 03 D3 D4 A3")
    if bad:
        raise RuntimeError("; ".join(bad))
    return "status list stops before the party-name tiles 0xDB..0xDF"


def t_name_selector_operands():
    bad = [f"{address:06X}" for _, _, address, _, english in ins.load_translations()
           if any(token in english.upper() for token in ("{04C0}", "{04E8}", "{05E8}", "{05E4}"))]
    if bad:
        raise RuntimeError("missing name selector operand: " + ", ".join(bad))
    import vwf_rom_harness as vwf
    if vwf.name_control_at(bytes.fromhex("04c0"), 0) is not None:
        raise RuntimeError("truncated name selector was accepted")
    for selector in (4, 5, 6, 7, 9):
        raw = bytes((4, 0xC0, selector))
        if vwf.name_control_at(raw, 0) != (int.from_bytes(raw, "big"), 3):
            raise RuntimeError(f"wrong name selector width for {selector}")
    return "complete three-byte story-name selectors; truncated forms refused"


def t_floor_item_names():
    from dungeon_items import ITEMS
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    original = ins.ROM.read_bytes()
    if len(ITEMS) != 58:
        raise RuntimeError("floor-item table must contain 58 named entries")
    for index, (_japanese, english) in enumerate(ITEMS):
        at = 0x34B26 + index * 2
        pointer = int.from_bytes(built[at:at + 2], "little")
        offset = 0x30000 + pointer
        if not 0x37640 <= offset < 0x38000:
            raise RuntimeError(f"floor item {index} points outside reserved English region")
        expected = ins.encode(english) + b"\0"
        if built[offset:offset + len(expected)] != expected:
            raise RuntimeError(f"floor item {index}: wrong English payload")
    if built[0x34B9A:0x34BA6] != original[0x34B9A:0x34BA6]:
        raise RuntimeError("blank floor-item pointers changed")
    return "58 full English floor-item names; six blank entries preserved"


def t_personality_labels():
    from personality_labels import LABELS
    built = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    for index, (_jp, english) in enumerate(LABELS):
        at = 0x145BF + index * 2
        pointer = int.from_bytes(built[at:at + 2], "little")
        target = 0x10000 + pointer
        expected = ins.encode(english) + b"\0"
        if not 0x17E00 <= target < 0x18000 or built[target:target + len(expected)] != expected:
            raise RuntimeError(f"wrong relocated personality label {index}")
    return "18 full English insertion labels, including the first HONEST entry"


def t_rc8_text():
    """Check actual RC8 labels, including overlapping records and shared dialogue."""
    import dialogue_case
    import packed_labels
    import rc8_early
    import rc8_middle
    import rc8_late

    rom = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    lines = dialogue_case.redirected({row[2]: row[4] for row in ins.load_translations()})
    revisions = rc8_early.ENTRIES | rc8_middle.ENTRIES | rc8_late.ENTRIES
    if rom[0x13E00A:0x13E00F] != b"Fled\0":
        raise RuntimeError("Wrong escape result")
    if "Head up to reach Martel's room." not in lines[0x09C307]:
        raise RuntimeError("Wrong house directions")
    for address, text in revisions.items():
        if lines.get(address) != text or ins.encode_dialogue(text) not in rom:
            raise RuntimeError(f"missing reviewed dialogue at {address:06X}")
    for table, end, group in packed_labels.GROUPS:
        for index, (_, label) in enumerate(group):
            site = table + index * 2
            target = (site & ~0x3FFF) - 0x4000 + int.from_bytes(rom[site:site+2], "little")
            if not group[0][0] <= target < end or rom[target:rom.index(0, target, end)].upper() != ins.encode(label):
                raise RuntimeError(f"wrong RC8 pointer for {label} at {site:06X}")
    for site, label in ((0x14640, "Fiery"), (0x146EF, "Allure"), (0x146F7, "Charming"),
                        (0x1470B, "Maiden"), (0x1470D, "Pleaser")):
        target = 0x10000 + int.from_bytes(rom[site:site+2], "little")
        if not rom.startswith(label.encode("ascii") + b"\0", target):
            raise RuntimeError(f"wrong personality label at {site:06X}, expected {label}")
    for label in ("Dhaos Attack", "Dhaos Laser", "Dhaos Beam", "Tiger Blade", "Demon Fang",
                  "Rising Phoenix", "Thunder Punch", "Efreet"):
        if label.encode("ascii") + b"\0" not in rom[0x1F8000:0x1FA000]:
            raise RuntimeError(f"missing battle name {label}")
    return f"{len(revisions)} reviewed entries, repacked titles, trait and battle labels"


def t_tactics():
    import tactics
    labels = ("SKILLS", "ATTACK", "HEAL HP", "MIXED", "AIM FAR", "GUARD")
    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        rom = menu_image(name)
        if rom[0x13DFB0:0x13DFB7] != b"WHO?  \0":
            raise RuntimeError(f"{name}: battle tactics prompt must clear six cells")
        for index, label in enumerate(labels):
            first, second = tactics.HELP[index]
            for table, expected in ((0xF925, label), (0xF961, first.ljust(18) + second.ljust(14))):
                site = table + 2 * index
                addr = 0x8000 + int.from_bytes(rom[site:site+2], "little")
                data = ins.encode(expected) + b"\0"
                if rom[addr:addr+len(data)] != data:
                    raise RuntimeError(f"{name}: invalid tactics entry at {site:X}")
        if rom[0x1080C:0x1081B] != bytes.fromhex("21 44 d4 06 0e 22 3c 05 20 fb af 22 22 22 22"):
            raise RuntimeError(f"{name}: tactics must clear the last four cells")
    return "six tactics and two-row help in both builds"


def t_inventory_help():
    """Follow bank 9 pointers for item IDs 1-239, including original ASCII labels."""
    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        rom = menu_image(name)
        for site in range(0x25C9D, 0x25E7B, 2):
            addr = 0x20000 + int.from_bytes(rom[site:site+2], "little")
            if not 0x25E99 <= addr < 0x26E36:
                raise RuntimeError(f"{name}: unexpected help pointer at {site:X}")
            line = rom[addr:rom.index(0, addr, addr+17)]
            if not line.strip() or any(c != 0xA1 and not 32 <= c <= 90 for c in line):
                raise RuntimeError(f"{name}: invalid item help at {addr:X}: {line!r}")
            if 0x25D81 <= site < 0x25DA1:
                amount = (60, 40, 80, 120, 70, 250, 200, 160, 220, 300, 450, 520,
                          710, 980, 1800, 10000)[(site-0x25D81)//2]
                if line != ins.encode(f"ADDS {amount} FOOD."):
                    raise RuntimeError(f"{name}: incorrect food amount at {addr:X}")
    return "239 inventory descriptions in both builds"


def t_secret_memo():
    import re
    import quest_memo

    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        rom = menu_image(name)
        if rom[0x12443:0x12449] != b"QUESTS":
            raise RuntimeError(f"{name}: missing Secret Memo heading")
        for n in range(1, 31):
            expected = quest_memo.ROWS.get(n, "").split("|")
            for field in range(-1, 8):
                site = (0xE825 + 2*(n-1) if field == -1 else
                        0xE978 + 16*(n-1) + 2*field)
                addr = 0x8000 + int.from_bytes(rom[site:site+2], "little")
                if not (0xE861 <= addr < 0xE978 if field == -1 else
                        0xEB58 <= addr < 0xF924 or 0xFC00 <= addr < 0x10000):
                    raise RuntimeError(f"{name}: invalid memo pointer at {site:X}")
                line = rom[addr:rom.index(0, addr, min(addr+17, 0x10000))]
                cells = re.sub(rb"\x04(?:[\xda\xdb]|\xc0[\x06\x07])", b"XXXXXX", line)
                if not re.fullmatch(rb"[ A-Z0-9!?.:\xa1]+", cells) or len(cells) > (11 if field == -1 else 16):
                    raise RuntimeError(f"{name}: memo {n} field {field} invalid: {line!r}")
                if 0 <= field < len(expected) and expected[field] and line != ins.encode(expected[field]):
                    raise RuntimeError(f"{name}: memo {n} field {field} differs from script")
        for site in (0xE984, 0xE994, 0xE9A4, 0xE9C4, 0xE9D4, 0xE9F4,
                     0xEA04, 0xEA14, 0xEA24, 0xEA44, 0xEA54, 0xEB54):
            addr = 0x8000 + int.from_bytes(rom[site:site+2], "little")
            year = b"4203" if site in (0xE9C4, 0xE9D4, 0xEA54) else b"4408"
            if rom[addr:addr+14] != year + b" VALHALLA\0":
                raise RuntimeError(f"{name}: wrong memo location at {site:04X}")


def t_battle_commands():
    """The battle cursor uses three fixed rows and columns zero and six."""
    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        rom = menu_image(name)
        rows = rom[0x13DF91:0x13DFB0].split(b"\0", 1)[0].split(b"\x01")
        if len(rows) != 3 or rom[0x13DFAF] != 0:
            raise RuntimeError(f"{name}: expected three terminated battle command rows")
        for row, (left, right) in zip(rows, [(b"SKILL", b"ITEM"), (b"ATK", b"TAC"), (b"DEF", b"RUN")]):
            if row[:6] != left.ljust(6) or row[6:] != right:
                raise RuntimeError(f"{name}: battle cursor misaligned on {row!r}")
    return "all six commands aligned in both ROMs"


def t_field_notices():
    """Read the bank-1 messages that the script extractor skips."""
    notices = {
        0x4D45: "NO ROOM FOR{01}{05E8FD}!",
        0x4D58: "IT WAS EMPTY!",
        0x4D66: "{04E8FD} POISONED!",
        0x4D75: "{04E8FD} IS NUMB!",
        0x4D82: "{04E8FD} PETRIFIED",
        0x4DDB: "NEW FORM!",
    }
    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        rom = menu_image(name)
        for address, message in notices.items():
            expected = ins.encode(message) + b"\0"
            if rom[address:address + len(expected)] != expected:
                raise RuntimeError(f"{name} has an invalid field notice at {address:#x}")
    return "six bank-1 notices in both builds, including name and item selectors"


def t_map_coverage():
    """Map references are independent of the extraction boundaries and language filters."""
    import audit_map_text as maps
    import dialogue_case
    import extract
    from dialogue_stream import tokens
    source = ins.ROM.read_bytes()
    built = (ROOT / "build/topnd_en_vwf.gbc").read_bytes()
    rows = {row[2]: row[4] for row in ins.load_translations()}
    redirects = dialogue_case.redirected(rows)
    starts = set(maps.verified_starts(source))
    pairs = maps.maps(source)
    if len(starts) != 53 or len(pairs) != 35 or sum(map(len, pairs.values())) != 211:
        raise RuntimeError("map reference coverage changed")
    if maps.maps(built) != pairs or set(maps.verified_starts(built, check_size=False)) != starts:
        raise RuntimeError("a live map reference changed")
    extracted = {a for bank in {a // 0x4000 for a in starts} for a, _ in extract.bank_strings(source, bank)}
    gifts = {0x0777BB, 0x0A3F2B}
    missing = (starts | {a + 5 for a in gifts}) - (rows.keys() & extracted)
    if missing or (starts - gifts - redirects.keys()):
        raise RuntimeError(f"map entries missing: {sorted(missing | (starts - gifts - redirects.keys()))}")
    for a in gifts:
        parts = list(tokens(built, a))
        if b"".join(raw for _, raw in parts) != ins.encode_dialogue(" {05C8A100} is now yours.|") + b"\0":
            raise RuntimeError(f"split gift broken at {a:06X}")
    # Scan independently of the script inventory. Bank-leading rows may
    # start at the bank ID, so compare the actual in-place text too.
    candidates = list(maps.audit(source, built, set()))
    if candidates:
        raise RuntimeError(f"remaining map text: {len(candidates)}, first {candidates[0]}")
    return "53 messages, 35 map pairs, 211 records"


def t_expanded_redirects():
    """Follow every production redirect, including the first stream after a bank rollover."""
    import dialogue_case
    import vwf_expanded as ex
    ENTRIES = dialogue_case.redirected({row[2]: row[4] for row in ins.load_translations()})
    rom = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    seen = set()
    banks = set()
    records = []
    for table in ex.TABLE_BANKS:
        pos = table * 0x4000 + ex.TABLE - 0x4000
        while pos < (table + 1) * 0x4000 and rom[pos]:
            if (rom[pos] >= ex.SECOND_TABLE_FROM) != (table == ex.TABLE_BANKS[1]):
                raise RuntimeError(f"redirect in the wrong table at {pos:#x}")
            records.append(pos)
            pos += 6
        if pos >= (table + 1) * 0x4000 or rom[table * 0x4000] != table:
            raise RuntimeError(f"table bank {table:02X} lacks its terminator or its bank id")
    for pos in records:
        src, lo, hi, out_lo, out_hi, bank = rom[pos:pos + 6]
        address = src * 0x4000 + (hi * 256 + lo) - 0x4000
        if address in seen or address not in ENTRIES or not 0x40 <= hi < 0x80:
            raise RuntimeError(f"invalid redirect source at {pos:#x}")
        payload = ins.encode_dialogue(ENTRIES[address]) + b"\0"
        ptr = out_hi * 256 + out_lo
        if bank not in ex.h.DIALOGUE_BANKS or not 0x4000 <= ptr <= 0x8000 - len(payload):
            raise RuntimeError(f"invalid destination for {address:#x}")
        start = bank * 0x4000 + ptr - 0x4000
        if rom[start:start + len(payload)] != payload:
            raise RuntimeError(f"wrong expanded text for {address:#x}")
        banks.add(bank)
        seen.add(address)
    if seen != set(ENTRIES):
        raise RuntimeError("missing expanded redirects")
    if 0x087D07 not in seen:
        raise RuntimeError("Water Cave entrance is missing from the dialogue redirects")
    for bank in banks:
        if rom[bank * 0x4000] != bank:
            raise RuntimeError(f"bank {bank:02X} does not start with its own id, so inserted names can break (D55)")
    return f"{len(seen)} streams in {len(banks)} banks, each with its bank id"


def t_dialogue_tails():
    """The comma must keep its tail, or it looks like a full stop (D55)."""
    import vwf_rom_harness as vwf
    rom = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    base = vwf.FONT_BANK * 0x4000 - 0x4000

    def rows(glyph):
        at = base + vwf.FONT_ADDR + 8 * glyph
        return rom[at:at + 8]

    charset = (vwf.OUT / "charset.txt").read_text(encoding="utf-8")
    comma = rows(rom[base + vwf.LOOKUP_ADDR + ins.ENGLISH[","] - 0x20])
    stop = rows(charset.index("."))
    letter = rows(rom[base + vwf.LOOKUP_ADDR + ord("A") - 0x20])
    if comma == stop or not comma[7] or stop[7] or letter[7] or not letter[6]:
        raise RuntimeError(f"comma {comma.hex()}, full stop {stop.hex()}, A {letter.hex()}")
    return "comma and full stop differ; the bottom row is kept for tails"


def t_vwf_wram_bank_order():
    """VWF hooks may only re-enable interrupts after SVBK is back on the game's WRAM bank 1.

    The renderer keeps its state in bank 2; the VBlank sound driver reads its own state from bank 1
    (D000-DFFF). An EI with SVBK=2 lets the sound driver run against bank-2 bytes, clearing NR51 and
    pausing the music for several frames at every page flush (fixed after RC6).
    """
    import gbdis
    import vwf_rom_harness as vwf
    code = vwf.full_dispatch_routine()
    bank, prev, eis, pc = 1, None, 0, 0
    while pc < len(code):
        text, size = gbdis.decode(code, pc)
        if text == "LDH (FF70),A":
            if prev == "LD A,02":
                bank = 2
            elif prev == "LD A,01":
                bank = 1
            else:
                raise RuntimeError(f"unexpected SVBK write after {prev!r} at dispatch offset {pc:#x}")
        elif text == "EI":
            eis += 1
            if bank != 1:
                raise RuntimeError(f"dispatch runs EI with SVBK={bank} at offset {pc:#x}")
        prev = text
        pc += size
    if eis < 8:
        raise RuntimeError(f"only {eis} EI sites found in the VWF dispatch")
    return f"{eis} EI sites, SVBK=1 at each"


MENU_EDITS = {}


def menu_letters(rom, base):
    """Addresses of the codes 0x61-0x7A in the strings that script/menu_casing.py lists, control codes skipped."""
    import menu_case
    import menu_casing
    starts = set()
    for start, end, _style in menu_casing.RANGES:
        while start < end:
            starts.add(start)
            start = rom.index(0, start) + 1
    for table, count in ((menu_casing.QUIZ[0] + 2 * menu_casing.QUIZ[1], menu_casing.QUIZ[1]),
                         (menu_casing.QUESTS[0], menu_casing.QUESTS[1] * 8)):
        for at in range(table, table + 2 * count, 2):
            starts.add(table // 0x4000 * 0x4000 - 0x4000 + int.from_bytes(rom[at:at + 2], "little"))
    found = set()
    for at in starts:
        start, letters, japanese = at, set(), False
        while rom[at]:
            size = menu_case.token_length(rom, at)
            if size == 1 and ins.DIALOGUE["a"] <= rom[at] <= ins.DIALOGUE["z"]:
                letters.add(at)
            japanese |= size == 1 and rom[at] >= 0x80 and rom[at] != 0xA1 and rom[at] not in menu_case.QUOTES
            at += size
        # an unused original string holds kana codes, and what the base has as well is data or kana
        if not japanese and rom[start:at] != base[start:at]:
            found |= letters
    return found


def menu_edits():
    """{address: byte with capitals} of every menu cell and letter the small font changed in the main build (D57).

    Proves each one on the way: casing the capitals again gives the same text, and a label's tiles, looked up in the
    pictures the ROM uploads for that page, show the label drawn in the small font.
    """
    if MENU_EDITS:
        return MENU_EDITS
    import label_tiles
    import menu_case
    import menu_labels
    import menu_names
    import menu_text
    import vwf_rom_harness as vwf
    base =(ROOT / "build" / "topnd_en.gbc").read_bytes()
    rom = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    edits = {}
    capitals = bytearray(rom)
    for at in menu_letters(rom, base):
        capitals[at] -= ins.DIALOGUE["a"] - ord("A")
    again = bytearray(capitals)
    menu_case.apply(again)
    wrong = next((at for at in range(len(base)) if again[at] != rom[at]), None)
    if wrong is not None:
        raise RuntimeError(f"menu text at {wrong:#x} is {rom[wrong]:02X}, script/menu_casing.py gives {again[wrong]:02X}")
    for at, old, new in menu_text.COLUMNS:
        if base[at:at + len(old)] != old or capitals[at:at + len(new)] != new:
            raise RuntimeError(f"menu columns at {at:#x} are not the expected ones")
        capitals[at:at + len(old)] = old
    # the names of D58: every pointer and string is the one script/menu_name_list.py gives, and it fits its field
    for at, new in menu_names.edits(base, ins.ROM.read_bytes(), vwf.font_tables(vwf.font.MENU)):
        if capitals[at:at + len(new)] != new:
            raise RuntimeError(f"the full names at {at:#x} are not the expected ones")
        capitals[at:at + len(new)] = base[at:at + len(new)]
    edits.update((at, capitals[at]) for at in range(len(base)) if capitals[at] != rom[at])

    # follow bank A1 the way the uploader does: end of the glyph list -> blocks of (target, length, source)
    bank = label_tiles.BANK * 0x4000 - 0x4000

    def word(cpu):
        return int.from_bytes(rom[bank + cpu:bank + cpu + 2], "little")

    if rom[bank + 0x4000] != label_tiles.BANK or rom[menu_text.BANK * 0x4000] != menu_text.BANK:
        raise RuntimeError("a menu font bank does not start with its own id")
    uploads, at = {}, label_tiles.INDEX
    while word(at):
        shown, block = {}, word(at + 2) + 1
        pictures = rom[bank + block - 1] * 0x4000 - 0x4000
        while word(block):
            target, length, source = (word(block + i) for i in (0, 2, 4))
            for i in range(0, length, 16):
                shown[(target + i >> 4) & 0xFF] = rom[pictures + source + i:pictures + source + i + 16]
            block += 6
        uploads[word(at)] = shown
        at += 4
    font = label_tiles.Font(vwf.font_tables(vwf.font.MENU))
    if {p["name"] for p in menu_labels.PAGES} != menu_labels.RESERVED.keys():
        raise RuntimeError("review dynamic tile reservations for every label page")
    for page in menu_labels.PAGES:
        end = 0x4000 + label_tiles.glyph_list(rom, page["list"])[1] % 0x4000
        shown = uploads[end]
        for low, high in menu_labels.RESERVED[page["name"]]:
            collisions = shown.keys() & set(range(low, high + 1))
            if collisions:
                raise RuntimeError(f"{page['name']}: picture uses reserved tile {min(collisions):02X}")
        if page["name"] == "shop" and (shown.get(0x7A) != bytes(16) or
                any(rom[i:i+2] != b"\x3e\x7a" for i in (0x22410, 0x22559))):
            raise RuntimeError("shop price padding is no longer blank")
        # Fixed pictures must survive the game's later name uploads. The price
        # and CP loops also refer directly to the original dot in each list.
        if page["name"] in ("tailor", "costume change"):
            if page["name"] == "tailor":
                dynamic, dot = range(0x60, 0x8A), 0xAB
            else:
                dynamic, dot = range(0x58, 0x8E), 0xDA
            original, _ = label_tiles.glyph_list(rom, page["list"])
            if original.get(dot) != 0xA5 or dot in shown or set(dynamic).intersection(shown):
                raise RuntimeError(f"{page['name']}: label tiles conflict with names or the dot separator")
        for at, cells, text, option in ((*label, None)[:4] for label in page["labels"]):
            right = text.startswith(">")
            text = text.lstrip(">")
            want = font.picture(text, cells, right) if text else [bytes(16)] * cells
            for i, tile in enumerate(rom[at:at + cells]):
                filler = tile == option or tile == page.get("blank")       # the frame's line, or the page's empty tile
                if shown.get(tile, bytes(16) if filler else None) != want[i]:
                    raise RuntimeError(f"{page['name']}: cell {i} of {text!r} at {at + i:#x} shows another picture")
                if tile != base[at + i]:
                    edits[at + i] = base[at + i]
    MENU_EDITS.update(edits)
    return MENU_EDITS


def menu_image(name):
    """A build for the checks that know menus in capitals: the main build with its proven small-font edits undone."""
    rom = bytearray((ROOT / "build" / name).read_bytes())
    if name == "topnd_en_vwf.gbc":
        for at, byte in menu_edits().items():
            rom[at] = byte
    return bytes(rom)


def t_menu_font():
    """Menu strings and labels are in the small font, and nothing the player's typing is compared with has changed."""
    import menu_casing
    import vwf_rom_harness as vwf
    edits = menu_edits()
    base = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    rom = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    table, count = menu_casing.QUIZ
    for i in range(count):
        at = 0x8000 + int.from_bytes(rom[table + 2 * i:table + 2 * i + 2], "little")
        end = base.index(0, at)
        if rom[at:end + 1] != base[at:end + 1]:
            raise RuntimeError(f"default name or typed answer {i} at {at:#x} is no longer in capitals")
    for at in menu_letters(rom, base):
        if not rom[vwf.MARKER_BASE + (at >> 3)] >> (at & 7) & 1:
            raise RuntimeError(f"small letter at {at:#x} would be kana in the dialogue renderer, which prints place names")
    if len(edits) < 10000:
        raise RuntimeError(f"only {len(edits)} menu cells use the small font")
    return f"{len(edits)} menu letters and cells"


def t_description_rows():
    """Costume and personality descriptions fill rows of 16 letters. RC4 lost the spaces between the rows, so words were cut."""
    import form_descriptions
    dump, base = ins.ROM.read_bytes(), (ROOT / "build" / "topnd_en.gbc").read_bytes()
    rom = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    starts = [0x8000 + int.from_bytes(rom[at:at + 2], "little") for at, _off in form_descriptions.entries(dump)]
    # (pointer table in bank 5, entries): personalities of the boy, the girl and the pet
    for table, count in ((0x147AD, 21), (0x14A7E, 21), (0x14D53, 3)):
        starts += [0x10000 + int.from_bytes(rom[table + 2 * i:table + 2 * i + 2], "little") for i in range(count)]
    for at in starts:
        text = rom[at:rom.index(0, at)]
        if text.upper() != base[at:at + len(text)].upper():
            raise RuntimeError(f"the description at {at:#x} is not the one of the 2 MiB base")
        if len(text) > 16 and text[15] != 0x20 and text[16] != 0x20:
            raise RuntimeError(f"the description at {at:#x} cuts a word: {text!r}")
    return f"{len(starts)} descriptions"


def t_dialogue_case():
    """a-z share their codes with kana, so only text the variable-width renderer draws may use them (D56).

    Reads the ROM: every such code in a script line must be marked for that renderer, no menu bank may gain one, the
    dialogue must really be in upper and lower case, and names from a Japanese save must still find their kana tiles.
    """
    import dialogue_case
    import vwf_rom_harness as vwf
    from dialogue_stream import tokens
    rom = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    base = (ROOT / "build" / "topnd_en.gbc").read_bytes()
    dump = ins.ROM.read_bytes()
    small = 0
    for _name, _line, address, _jp, english in ins.load_translations():
        for at, raw in tokens(rom, address + (address % 0x4000 == 0)):
            if len(raw) > 1 or raw[0] not in vwf.KANA_CODES:
                continue
            if not dialogue_case.is_story(address):
                if rom[at] != base[at] and at not in menu_edits():
                    raise RuntimeError(f"menu text at {address:#x} has a small letter")
                continue
            if not rom[vwf.MARKER_BASE + (at >> 3)] >> (at & 7) & 1:
                raise RuntimeError(f"small letter at {at:#x} would be drawn with the original font, as kana")
            small += 1
    if small < 50000:
        raise RuntimeError(f"only {small} small letters: the dialogue was not converted")
    font = vwf.FONT_BANK * 0x4000 - 0x4000
    for i, code in enumerate(vwf.KANA_CODES):
        slot = vwf.KANA_INDEX + i
        glyph = rom[font + vwf.LOOKUP_ADDR + slot]
        tile = dump[0x2A * 0x4000 + 0x190B + code * 16:][:16:2]
        if (rom[font + vwf.FONT_ADDR + 8 * glyph:][:8] != tile or rom[font + vwf.WIDTH_ADDR + glyph] != 8 or
                rom[font + vwf.FULL_WIDTH_ASCII_ADDR + slot] != 8):
            raise RuntimeError(f"kana {code:02X} of a Japanese save is not drawn from its own tile")
    return f"{small} small letters, all on the new font; {len(vwf.KANA_CODES)} kana kept for names"


def t_bps_format():
    """make_bps must read a patch assembled by hand from the BPS specification, and write one it can read back.

    A round trip alone proved nothing: until RC2 the encoder and decoder shared the same non-standard layout (D52).
    """
    import zlib
    import make_bps
    source, target = b"abcdefgh", b"abcdXYdefXYde"
    body = (b"BPS1" + bytes([0x88, 0x8D, 0x80])     # sizes 8 and 13, no metadata
            + bytes([0x8C])                         # SourceRead 4
            + bytes([0x85]) + b"XY"                 # TargetRead 2
            + bytes([0x8A, 0x86])                   # SourceCopy 3, cursor +3
            + bytes([0x8F, 0x88]))                  # TargetCopy 4, cursor +4
    body += zlib.crc32(source).to_bytes(4, "little") + zlib.crc32(target).to_bytes(4, "little")
    patch = body + zlib.crc32(body).to_bytes(4, "little")
    if make_bps.decode(patch, source) != target:
        raise RuntimeError("the hand-made specification patch decodes wrongly")
    if make_bps.decode(make_bps.encode(source, target), source) != target:
        raise RuntimeError("round trip differs")
    return "all four actions follow the published format"


def t_typed_answers():
    """Every typed answer is stored, reachable, short enough for its field, and shown by the dialogue that teaches it."""
    import quiz_answers as quiz
    from vwf_expanded_text import ENTRIES
    taught = {8: 0x73A68, 11: 0x8B95D, 12: 0x83BD5, 13: 0x796F1, 14: 0x7972E, 15: 0x79777, 16: 0x797D1,
              17: 0x79A3D, 18: 0x79A76, 19: 0x79ABF}
    if set(taught) != set(quiz.ANSWERS):
        raise RuntimeError("a typed answer has no dialogue line listed here")
    for name in ("topnd_en.gbc", "topnd_en_vwf.gbc"):
        rom = (ROOT / "build" / name).read_bytes()
        for entry, (answer, _prompt) in quiz.ANSWERS.items():
            at = 0xC000 + int.from_bytes(rom[quiz.TABLE + 2 * entry:quiz.TABLE + 2 * entry + 2], "little") - 0x4000
            if rom[at:rom.index(0, at)] != ins.encode(answer):
                raise RuntimeError(f"{name}: typed answer {entry} is not {answer!r}")
            if rom[quiz.LIMITS + entry] != len(answer) + 1:
                raise RuntimeError(f"{name}: typed answer {entry} has the wrong length limit")
    for entry, address in taught.items():
        if quiz.ANSWERS[entry][0] not in ENTRIES[address].upper():      # the keyboard only has capitals
            raise RuntimeError(f"line {address:#x} does not show the answer {quiz.ANSWERS[entry][0]!r}")
    return f"{len(taught)} answers in both builds"


def t_arcana_reward_starts():
    """Card rewards must translate from the live string start, not the extractor's old six-byte suffix."""
    starts = (0x64690, 0x64FD5, 0x65C3F, 0x6647B, 0x6700D,
              0x6CC2E, 0x6D768, 0x6E610, 0x6FCE2,
              0x71293, 0x72158, 0x73838,
              0x7765D, 0x7B0AE, 0x7BDDA, 0xA3E07, 0xABE09)
    original = ins.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    extracts = ins.extracted_japanese()
    rows = {row[2] for row in ins.load_translations()}
    english = ins.encode_dialogue("Got Arcana Card.|")
    if (cs.pointer_prefix_length(original, 0x928E1)
            or not extracts.get(0x928E1, "").startswith("アルカナカードを22")
            or 0x928E1 not in rows or 0x928E7 in rows
            or not built[0x928E1:].startswith(ins.encode_dialogue("You have all 22 Arcana Cards!|"))):
        raise RuntimeError("Misty must read the full Arcana string at 0928E1")
    for addr in starts:
        if cs.pointer_prefix_length(original, addr):
            raise RuntimeError(f"Arcana prefix mistaken for a pointer table at {addr:#x}")
        if not extracts.get(addr, "").startswith("アルカナカード") or addr not in rows or addr + 6 in rows:
            raise RuntimeError(f"Arcana extract or translation starts at the wrong address: {addr:#x}")
        prefix = ins.encode_dialogue("Got Arcana Card|") if addr in (0x7765D, 0xA3E07) else english
        if built[addr:addr + len(prefix)] != prefix:
            raise RuntimeError(f"Arcana reward still has an untranslated prefix at {addr:#x}")
    return f"{len(starts)} complete Arcana reward messages"


def t_personality_result_labels():
    """The two result panels' raw glyph lists and fixed five-cell trait rows must be English."""
    import menu

    original = ins.ROM.read_bytes()
    built = menu_image("topnd_en_vwf.gbc")
    patches = [(at, old, new) for at, old, new, why in menu.BYTES
               if why.startswith("personality result:")]
    if len(patches) != 2 + 6 + 6 + 3 + 6 + 3:
        raise RuntimeError(f"expected two glyph lists and 24 trait rows, got {len(patches)} patches")
    for at, old, new in patches:
        if original[at:at + len(old)] != old or built[at:at + len(new)] != new:
            raise RuntimeError(f"personality result patch missing at {at:#x}")
        if len(new) == 6 and (new[0] != 5 or any(tile and not 0x2B <= tile <= 0x44 for tile in new[1:])):
            raise RuntimeError(f"personality label exceeds its five-cell English glyph region at {at:#x}")
    return "both glyph lists and all 24 trait rows are English within the bar boundary"


def t_postvictory_choice_prompts():
    """The question must finish on the same page and retain the wait marker before its choices."""
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    for at, question in ((0xA0013, "Trust in fate?|"), (0xA0098, "Who is Arche?|")):
        expected = ins.encode_dialogue(question) + b"\0"
        if built[at:at + len(expected)] != expected:
            raise RuntimeError(f"postvictory choice prompt or page marker is missing at {at:#x}")
    return "both full questions pause before their choices"


def main():
    fast = "--fast" in sys.argv
    print("== checks")
    check("dump matches rom.sha1", t_rom)
    check("character table self-test", t_charmap)
    check("checksum-only rebuild is a no-op", t_roundtrip)
    check("every mapped string decodes and re-encodes", t_roundtrip_strings)
    check("translations exist, match the ROM and fit", t_translations)
    check("story-name selectors include their operands", t_name_selector_operands)
    check("dungeon floor-item names are English", t_floor_item_names)
    check("personality insertion labels are English", t_personality_labels)
    check("Arcana rewards begin in English", t_arcana_reward_starts)
    check("expanded dialogue redirects", t_expanded_redirects)
    check("map dialogue coverage", t_map_coverage)
    check("dialogue comma keeps its tail", t_dialogue_tails)
    check("VWF dispatch restores WRAM bank 1 before EI", t_vwf_wram_bank_order)
    check("small letters only where the new font draws", t_dialogue_case)
    check("menus use the small font", t_menu_font)
    check("menu descriptions break between words", t_description_rows)
    check("typed answers match their dialogue", t_typed_answers)
    check("BPS patches use the published format", t_bps_format)
    check("dungeon and form notices", t_field_notices)
    check("battle command layout", t_battle_commands)
    check("Secret Memo heading and locations", t_secret_memo)
    check("inventory help fits one line", t_inventory_help)
    check("tactics labels and help panel", t_tactics)
    check("RC8 reviewed dialogue and labels", t_rc8_text)
    check("personality result labels are English", t_personality_result_labels)
    check("postvictory choice prompts are complete", t_postvictory_choice_prompts)
    check("overlapping translations are consistent", t_translation_overlaps)
    check("pointer tables are refused", t_pointer_guard)
    check("build touches only translated bytes", t_only_translated_bytes)
    check("bank id bytes are untouched", t_bank_headers)
    check("data-prefix record bytes are untouched", t_data_prefix)
    check("no translated string survives in an untranslated copy", t_duplicate_text)
    check("no page breaks inside a word", t_no_word_splits)
    check("menu screens are in the build", t_menu_applied)
    check("shop glyph list is English", t_shop_labels)
    check("banner pages fit their box", t_banner_pages)
    check("battle effect labels fit the panel", t_battle_effects)
    check("remaining UI runs draw English", t_remaining_ui_runs)
    check("trial-room labels are English", t_trial_rooms)
    check("battle item header row is skipped", t_ltphe_header)
    check("encyclopedia row 14 is blanked", t_encyclopedia_row14)
    check("status page tile 00 is blanked", t_status_blank)
    check("pause and CHG-list cursor are restored", t_cursor_restore)
    check("costume-info name tiles are preserved natively", t_costume_name_block)
    check("status list stops before the name field", t_status_name_field)
    check("unsafe Beta26/B-return menu changes are absent", t_baseline_menu)
    check("menu lists stay off the name field", t_name_field)
    check("form descriptions fill the text field", t_form_descriptions)
    check("item names are the full words", t_item_names)
    check("battle vocabulary is English", t_battle_names)
    check("map screen place names are English", t_map_names)
    check("dungeon map floor indicator is English", t_map_floor)
    check("name-entry keys store ASCII", t_name_keys)
    check("name-entry MODE page draws the same keys", t_name_mode_page)
    check("title subtitle box is English", t_title_art)
    check("title screen is English in the main build", t_title_screen)
    check("battle result words are English", t_battle_words)
    check("opening credits coverage", t_opening_credits)
    check("card after the opening credits is English", t_story_card)
    if not fast:
        check("build boots in the emulator", t_build_boots)

    print()
    if FAILS:
        print(f"{len(FAILS)} check(s) failed")
        raise SystemExit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()

