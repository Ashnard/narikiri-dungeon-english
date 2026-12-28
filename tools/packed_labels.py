"""Repack adjacent RC8 labels inside their original bank and pointer group."""

# Table start, exclusive end of text, (old address, new label).
GROUPS = (
    (0xE859, 0xE969, ((0xE957, "STAGE!"), (0xE961, "ENCOUNTER!"))),
    (0x25E59, 0x26D6A, ((0x26D48, "TREASURE HUNTER"), (0x26D56, "SUPERMODEL"),
                         (0x26D61, "CHASER"))),
    (0x25E6F, 0x26DF1, ((0x26DD3, "LILITH BEATER"), (0x26DE5, "BUNNY HUNTER"))),
)


def apply(image, encode):
    # Floating battle text uses BG tiles $11/$12, independent of the string at 13E022.
    if image[0x1194F0:0x119510] != bytes.fromhex(
            "7800fc787e04fc607c18fc607e1c1c007c00fe7c7e041c083c187e24e7424200"):
        raise ValueError("Unexpected Japanese miss graphic")
    rows = [0, 0x8A00, 0xD800, 0xAAEE, 0x8A88, 0x8AEE, 0x8A22, 0x8AEE, 0]
    tiles = bytearray()
    for shift in (8, 0):
        for y in range(8):
            ink = rows[y]
            edge = ink | rows[y+1] | rows[y-1]
            tiles.extend((((edge | edge << 1 | edge >> 1) >> shift) & 255, (ink >> shift) & 255))
    image[0x1194F0:0x119510] = tiles
    for table, end, group in GROUPS:
        start = group[0][0]
        bank_base = (start & ~0x3FFF) - 0x4000
        packed = bytearray()
        for index, (old, name) in enumerate(group):
            site = table + index * 2
            if int.from_bytes(image[site:site+2], "little") + bank_base != old:
                raise ValueError(f"Unexpected pointer at {site:X} for {name}")
            image[site:site+2] = (start + len(packed) - bank_base).to_bytes(2, "little")
            packed.extend(encode(name) + b"\0")
        if len(packed) > end - start:
            raise ValueError(f"Labels exceed their slots at {start:X}")
        image[start:end] = packed.ljust(end - start, b"\0")
