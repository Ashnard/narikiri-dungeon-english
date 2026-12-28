"""Bank 3 tactics help shares a fixed two-row tile buffer across selections."""

TABLE = 0xF961
START = 0xF96D
END = 0xFA35
ORIGINAL = (0xF96D, 0xF993, 0xF9B6, 0xF9D9, 0xF9F1, 0xFA15)
HELP = (
    ("USE STRONG SKILLS", "AT ANY TP COST"),
    ("AVOID SKILLS AND", "SAVE TP."),
    ("PRIORITIZE", "HEALING HP."),
    ("MIX ATTACKS", "AND SKILLS."),
    ("TARGET DISTANT", "ENEMIES."),
    ("ALWAYS GUARD.", "GOOD AT LOW HP"),
)


def apply(image, encode):
    # The six padded strings occupy 198 of the 200 available bytes.
    for index, (first, second) in enumerate(HELP):
        site = TABLE + 2 * index
        if int.from_bytes(image[site:site+2], "little") + 0x8000 != ORIGINAL[index]:
            raise ValueError(f"Unexpected tactics pointer at {site:X}")
        pos = START + index * 33
        data = encode(first).ljust(18) + encode(second).ljust(14) + b"\0"
        if len(data) != 33 or pos + len(data) > END:
            raise ValueError(f"Tactics help overflow at {site:X}")
        image[site:site+2] = (pos - 0x8000).to_bytes(2, "little")
        image[pos:pos+len(data)] = data
