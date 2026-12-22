"""Pack full floor-item labels into the menu's existing sixteen 8x8 tiles."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = 0x90
BASE = BANK * 0x4000
HOOK = 0x36A9E
ORIGINAL = bytes.fromhex("cd f7 04 16 4b 0d cd d9 06 54 5d 3e 10 cd 36 12")


def apply(image, source, tiles_for_text):
    sys.path.insert(0, str(ROOT / "script"))
    from dungeon_items import ITEMS
    from menu_case import title
    if source[HOOK:HOOK + len(ORIGINAL)] != ORIGINAL or image[HOOK:HOOK + len(ORIGINAL)] != ORIGINAL:
        raise ValueError("floor-item menu call site changed")
    if any(image[BASE:BASE + 0x4000]):
        raise ValueError("floor-item VWF bank already occupied")
    # C is the selector. Clamp unused entries to a blank row, then queue
    # 256 bytes from bank90:(4100 + selector*100) to tiles 20..2F at 9200.
    # The native caller still fills D445..D454 with those exact tile IDs.
    code = bytes.fromhex(
        "79 fe 3a 38 02 3e 3a c6 41 67 2e 00 e5 "
        "cd 81 0d 3e 01 12 13 3e 90 12 13 cd 7a 0d e1 "
        "11 00 92 01 00 01 cd fe 0c 01 08 06 cd ed 0c "
        "cd 81 0d 3e 02 12 13 af 12 cd 7a 0d c9")
    image[BASE] = BANK  # The stock far-call trampoline reads the bank ID here.
    image[BASE + 0x10:BASE + 0x10 + len(code)] = code
    for index, (_jp, english) in enumerate(ITEMS):
        tiles = tiles_for_text(title(english))
        if any(any(tile) for tile in tiles[16:]):
            raise ValueError(f"floor item {index} exceeds the one-line menu field: {english}")
        payload = b"".join(tiles[:16])
        if len(payload) != 256:
            raise ValueError("wrong menu tile payload length")
        at = BASE + 0x100 + index * 0x100
        image[at:at + 256] = payload
    hook = bytes.fromhex("cd f7 04 10 40 90 c3 ae 6a")
    image[HOOK:HOOK + len(ORIGINAL)] = hook + bytes(len(ORIGINAL) - len(hook))
