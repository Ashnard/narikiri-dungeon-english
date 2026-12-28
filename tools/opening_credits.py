"""English roles for the bonus-room opening in bank 0C. Keep the standard staff spellings."""

BASE = 0x2C000  # bank 0C CPU address -> file offset
STANDARD = 0x32691
ALTERNATE = 0x328DA
POOL = 0x32A15
NAMCO = 0x32B3F
END = 0x32B53
TABLE = 0x32C01
ROLES = {
    0x6989: "DREW THE HEROES", 0x699A: "WROTE THE STORY",
    0x69A7: "SET FIGHTER STATS", 0x69BA: "MADE THE GAME RUN",
    0x69CB: "DREW THE GAME ART", 0x69D9: "WROTE THE MUSIC",
    0x69E5: "MADE THE GB SING", 0x69F8: "DID A BIT OF EACH",
}


def word(data, pos):
    return int.from_bytes(data[pos:pos+2], "little")


def apply(rom, source):
    if rom[ALTERNATE:END] != source[ALTERNATE:END]:
        raise ValueError("Alternate opening already modified")
    # Sharing all 16 names frees the Japanese name pool up to the producer card.
    cursor = POOL
    pointers = {}
    for role, text in ROLES.items():
        raw = text.encode("ascii") + b"\0"
        if not text.strip() or len(text) > 18 or cursor + len(raw) > NAMCO:
            raise ValueError(f"Invalid opening role or pool overflow: {text!r}")
        pointers[role] = (cursor - BASE).to_bytes(2, "little")
        rom[cursor:cursor+len(raw)] = raw
        cursor += len(raw)
    for i in range(16):
        at = ALTERNATE + 7 + 10*i
        name = STANDARD + 9 + 10*i
        rom[at:at+4] = pointers[word(source, at)] + source[name:name+2]
    verify(rom, source)
    return {"staff": 16, "roles": len(pointers), "role_bytes": cursor - POOL}


def verify(rom, source):
    """Follow both selectors and read back all cards, including the final producer card."""
    if [BASE + word(rom, TABLE + i) for i in (0, 2)] != [STANDARD, ALTERNATE]:
        raise ValueError("Opening selectors changed")
    if rom[STANDARD:ALTERNATE] != source[STANDARD:ALTERNATE]:
        raise ValueError("Standard credits or shared names changed")
    if rom[ALTERNATE:ALTERNATE+7] != source[ALTERNATE:ALTERNATE+7]:
        raise ValueError("Alternate opening intro changed")
    seen = set()
    for i in range(16):
        pos = ALTERNATE + 7 + 10*i
        role = word(source, pos)
        addr = BASE + word(rom, pos)
        name = STANDARD + 9 + 10*i
        if role not in ROLES or not POOL <= addr < NAMCO:
            raise ValueError(f"Missing English role on opening card {i+1}")
        expected = ROLES[role].encode("ascii") + b"\0"
        if addr + len(expected) > NAMCO or rom[addr:addr+len(expected)] != expected:
            raise ValueError(f"Wrong English role on opening card {i+1}")
        if word(rom, pos+2) != word(source, name):
            raise ValueError(f"Wrong staff name on opening card {i+1}")
        if rom[pos+4:pos+10] != source[pos+4:pos+10]:
            raise ValueError(f"Opening timing or artwork changed after card {i+1}")
        seen.add(role)
    if len(seen) != 8 or seen != ROLES.keys():
        raise ValueError("Incomplete opening role coverage")
    if rom[pos+10:POOL] != source[pos+10:POOL] or rom[NAMCO:END] != source[NAMCO:END]:
        raise ValueError("Alternate producer card changed")
