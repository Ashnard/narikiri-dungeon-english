"""Reference VWF blitter, 2bpp tile expander, and display-list record encoder.

This is the byte-level oracle for the ROM routine. It deliberately does not access VRAM: tile uploads and map writes
are returned as records for the game's VBlank executor to consume.

    python -X utf8 tools/vwf_core.py --selftest
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINE_PX = 128
LINE_BYTES = LINE_PX // 8
HEIGHT = 8
TILE_COUNT = LINE_PX // 8
BOTTOM_TILE_COUNT = TILE_COUNT - 1
VRAM_TEXT_BASE = 0x8000
VRAM_TEXT_TILE = 0xE0
SCRATCH_TILES = 0xD400


def blit_glyph(bitmap: bytearray, x: int, rows: bytes) -> None:
    """OR one 8-pixel, MSB-left glyph into an 8x128 one-bit line bitmap at pen x."""
    if len(bitmap) != LINE_BYTES * HEIGHT or len(rows) != HEIGHT:
        raise ValueError("expected a 128x8 line bitmap and an 8-row glyph")
    if x < 0:
        raise ValueError("pen position cannot be negative")
    byte_x, shift = divmod(x, 8)
    for y, glyph_row in enumerate(rows):
        pos = y * LINE_BYTES + byte_x
        if pos < (y + 1) * LINE_BYTES:
            bitmap[pos] |= glyph_row >> shift
        spill = ((glyph_row << (8 - shift)) & 0xFF) if shift else 0
        if spill and byte_x + 1 < LINE_BYTES:
            bitmap[pos + 1] |= spill


def render_bitmap(text: str, glyphs: dict[str, bytes], widths: dict[str, int]) -> bytearray:
    """Build a line bitmap with the same pen advances and clipping rule as the golden renderer."""
    bitmap = bytearray(LINE_BYTES * HEIGHT)
    pen = 0
    for ch in text:
        if ch not in glyphs:
            ch = " "
        blit_glyph(bitmap, pen, glyphs[ch])
        pen += widths[ch]
        if pen >= LINE_PX:
            break
    return bitmap


def expand_tiles(bitmap: bytes) -> list[bytes]:
    """Expand one-bit line pixels into 16 2bpp tiles (both planes carry the same ink mask)."""
    if len(bitmap) != LINE_BYTES * HEIGHT:
        raise ValueError("expected an 8x128 line bitmap")
    tiles = []
    for tile_x in range(TILE_COUNT):
        out = bytearray()
        for y in range(HEIGHT):
            bits = bitmap[y * LINE_BYTES + tile_x]
            out.extend((bits, bits))
        tiles.append(bytes(out))
    return tiles


def executor_records(tiles: list[bytes], *, scratch: int = SCRATCH_TILES,
                     map_base: int = 0x9800, line: int = 0) -> bytes:
    """Encode eight-byte VBlank records: 0x03 command, copy header, then map write.

    The queue pointer addresses the command byte. The dispatcher advances once and calls
    the copy helper with a pointer to the four-byte copy header, then the map handler consumes
    three bytes. Together these consume the full eight-byte record.
    """
    if line not in (0, 1):
        raise ValueError("line must be 0 (top) or 1 (bottom)")
    expected_count = TILE_COUNT if line == 0 else BOTTOM_TILE_COUNT
    if len(tiles) != expected_count:
        raise ValueError(f"expected {expected_count} tiles for line {line}")
    tile_base = VRAM_TEXT_TILE if line == 0 else VRAM_TEXT_TILE + TILE_COUNT + 1
    map_row = 14 + line * 2
    records = bytearray()
    for index, tile in enumerate(tiles):
        if len(tile) != 16:
            raise ValueError(f"tile {index} is not 16 bytes")
        dst = VRAM_TEXT_BASE + (tile_base + index) * 16
        src = scratch + line * 0x100 + index * 16
        map_dst = map_base + map_row * 32 + 2 + index
        records.extend((0x03, dst & 0xFF, dst >> 8, src & 0xFF, src >> 8,
                        map_dst & 0xFF, map_dst >> 8, (tile_base + index) & 0xFF))
    return bytes(records)


def selftest() -> None:
    out = ROOT / "work" / "vwf"
    meta = json.loads((out / "font.json").read_text(encoding="utf-8"))
    charset = meta["charset"]
    font = (out / "font.bin").read_bytes()
    advance = (out / "widths.bin").read_bytes()
    if len(font) != len(charset) * 8 or len(advance) != len(charset):
        raise SystemExit("font table lengths do not match the generated charset")
    glyphs = {ch: font[i * 8:(i + 1) * 8] for i, ch in enumerate(charset)}
    widths = {ch: advance[i] for i, ch in enumerate(charset)}

    # Use the same font source to ask the independent Pillow golden renderer for expected bytes.
    from make_font_vwf import compose, to_tiles  # noqa: PLC0415
    from PIL import ImageFont  # noqa: PLC0415
    from make_font_vwf import FONTS, SIZE, glyph_bits  # noqa: PLC0415

    fnt = ImageFont.truetype(str(FONTS / meta["font"]), SIZE)
    golden_glyphs = {ch: glyph_bits(fnt, ch) for ch in charset}
    lines = ("THE CHEST WAS EMPTY. HOW ODD... I SHUT IT.",
             "MEL AND DIO WOKE IN THE WIZARD TOWER.",
             "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,!?'-:")
    for text in lines:
        bitmap = render_bitmap(text, glyphs, widths)
        golden = compose(text, golden_glyphs, widths)
        if bitmap != bytes(golden.tobytes()):
            raise SystemExit(f"blit bitmap differs from golden for {text!r}")
        actual_tiles = expand_tiles(bitmap)
        expected_tiles = [bytes(tile) for tile in to_tiles(golden)]
        if actual_tiles != expected_tiles:
            raise SystemExit(f"2bpp tile bytes differ from golden for {text!r}")
        top_records = executor_records(actual_tiles[:TILE_COUNT])
        if len(top_records) != TILE_COUNT * 8:
            raise SystemExit("executor queue must contain 16 eight-byte records")
        for index in range(TILE_COUNT):
            record = top_records[index * 8:(index + 1) * 8]
            expected_dst = VRAM_TEXT_BASE + (VRAM_TEXT_TILE + index) * 16
            expected_src = SCRATCH_TILES + index * 16
            expected_map = 0x9800 + 14 * 32 + 2 + index
            if record[:5] != bytes((0x03, expected_dst & 0xff, expected_dst >> 8,
                                    expected_src & 0xff, expected_src >> 8)):
                raise SystemExit(f"bad copy header in executor record {index}")
            if record[5:8] != bytes((expected_map & 0xff, expected_map >> 8,
                                     VRAM_TEXT_TILE + index)):
                raise SystemExit(f"bad map write or marker in executor record {index}")
        bottom = executor_records(actual_tiles[:BOTTOM_TILE_COUNT], line=1)
        expected_bottom_map = 0x9800 + 16 * 32 + 2
        if len(bottom) != BOTTOM_TILE_COUNT * 8:
            raise SystemExit("bottom-line queue must contain 15 eight-byte records")
        if bottom[0:5] != bytes((0x03, 0x10, 0x8F, 0x00, 0xD5)):
            raise SystemExit("bad bottom-line tile destination/source")
        if bottom[5:8] != bytes((expected_bottom_map & 0xff,
                                 expected_bottom_map >> 8, 0xF1)):
            raise SystemExit("bad bottom-line map destination/tile id")
    print(f"VWF reference matched Pillow golden for {len(lines)} fixed strings; live queue records encode")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if not args.selftest:
        parser.error("use --selftest")
    selftest()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
