"""insert_helpers.py: the parts of tools/insert.py that research probes need.

Kept separate so `tools/research/` probes can reuse the checksum fix without importing the whole CLI (and without
creating a circular dependency between the research tools and the build tools).
"""


def header_checksum(buf):
    x = 0
    for i in range(0x134, 0x14D):
        x = (x - buf[i] - 1) & 0xFF
    return x


def fix_checksum(buf):
    """Recompute the cartridge header checksum and the global checksum in place."""
    buf[0x14D] = header_checksum(buf)
    buf[0x14E] = 0
    buf[0x14F] = 0
    total = sum(buf) & 0xFFFF
    buf[0x14E] = total >> 8
    buf[0x14F] = total & 0xFF
    return buf
