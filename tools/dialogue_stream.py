"""Dialogue token boundaries from Japanese ROM bank-0 operand decoder 13CD.

Only call on a known dialogue entry, not arbitrary ROM data or menu records.
The legacy charmap decoder remains separate until its extracts are migrated.
"""


def token_width(data, offset):
    opcode = data[offset]
    if opcode not in (3, 4, 5, 6):
        return 1
    if offset + 1 >= len(data):
        raise ValueError("truncated control descriptor")
    descriptor = data[offset + 1]
    if descriptor & 0xF0 == 0xE0:
        return 3  # descriptor plus WRAM offset
    # 1408: signed byte; 1410: signed word; 1419: signed 24-bit;
    # 13F5: signed value encoded in descriptor itself.
    return 2 + (1, 2, 3, 0)[(descriptor >> 3) & 3]


def tokens(data, address, limit=2048):
    """Yield (absolute offset, bytes), including the real terminal zero.

    Stop at the current ROM bank boundary. Bytes >= 7 are glyph codes,
    including Japanese glyphs below ASCII space; only 0..6 dispatch controls.
    """
    end = min(len(data), address + limit, (address // 0x4000 + 1) * 0x4000)
    offset = address
    while offset < end:
        opcode = data[offset]
        width = token_width(data, offset)
        if offset + width > end:
            raise ValueError(f"truncated operand at {offset:06X}")
        yield offset, bytes(data[offset:offset + width])
        offset += width
        if opcode == 0:
            return
    raise ValueError("no dialogue terminator within bounded scan")
