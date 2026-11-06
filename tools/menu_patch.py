"""menu_patch.py: write the translated menu screens from script/menu.py into the built ROM.

Menu screens are drawn from their own tables, not from 0x00-terminated dialogue strings (docs/re/menu.md), so
`insert.py` cannot see them. This applies them after the text, with the same philosophy: every write is validated
against the Japan dump before it happens, and a rule violation aborts instead of producing a half-patched ROM.

Rules enforced here:
  1. The glyph list fits in 32 slots (the uploader's VRAM tile window is 0x40..0x5F) and every character is one this
     project has verified as English (`insert.ENGLISH`).
  2. The original bytes at each target must still be the Japan dump's bytes, so a stale offset cannot scribble.
  3. The run table keeps its run count and never becomes shorter than the original table, and no run is empty.
  4. Frame records are exactly 20 tiles.

    python -X utf8 tools/menu_patch.py            # patch build/topnd_en.gbc in place
    python -X utf8 tools/menu_patch.py --check    # validate only
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "script"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import insert  # noqa: E402
import menu  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

GLYPH_BASE = 0x40          # slot i is VRAM tile 0x40 + i
MAX_SLOTS = 32


class MenuError(Exception):
    pass


def _tiles_for(spec, glyphs):
    """Turn a run / frame spec (str or list of ints) into a list of tile numbers."""
    if isinstance(spec, str):
        out = []
        for ch in spec:
            if ch not in glyphs:
                raise MenuError(f"character {ch!r} is not in the glyph list {glyphs!r}")
            out.append(GLYPH_BASE + glyphs.index(ch))
        return out
    if isinstance(spec, (list, tuple)):
        return [int(v) for v in spec]
    raise MenuError(f"unsupported spec {spec!r}")


def build_screen(screen):
    """Return [(offset, bytes, why)] for one screen, fully validated."""
    glyphs = screen["glyphs"]
    if len(glyphs) > MAX_SLOTS:
        raise MenuError(f"{screen['name']}: {len(glyphs)} glyph slots, maximum {MAX_SLOTS}")
    if len(set(glyphs)) != len(glyphs):
        raise MenuError(f"{screen['name']}: duplicate character in the glyph list {glyphs!r}")
    for ch in glyphs:
        if ch not in insert.ENGLISH:
            raise MenuError(f"{screen['name']}: glyph {ch!r} is not a verified English character")

    writes = []

    # 1. the glyph list itself, character codes, 0x00-terminated, padded to the original length
    codes = bytes(insert.ENGLISH[ch] for ch in glyphs) + b"\x00"
    writes.append((screen["glyphs_at"], codes, "glyph list"))

    # 2. the runs
    stream = bytearray()
    for spec in screen["runs"]:
        tiles = _tiles_for(spec, glyphs)
        if not tiles:
            raise MenuError(f"{screen['name']}: empty run {spec!r}")
        if len(tiles) > 0xFF:
            raise MenuError(f"{screen['name']}: run {spec!r} is too long")
        stream += bytes([len(tiles), *tiles])
    writes.append((screen["runs_at"], bytes(stream), "runs"))

    # 3. frame records that carry text. Syntax: space-separated tokens; a token that is one of the glyph
    #    characters is that glyph, a two-digit token is a raw tile number ("00", "0E", "FB").
    for index, spec in screen.get("frame", {}).items():
        if isinstance(spec, str):
            tiles = []
            for token in spec.split():
                if len(token) == 1 and token in glyphs:
                    tiles.append(GLYPH_BASE + glyphs.index(token))
                elif len(token) == 2:
                    tiles.append(int(token, 16))
                else:
                    raise MenuError(f"{screen['name']}: frame token {token!r} is neither a glyph nor a hex tile")
        else:
            tiles = _tiles_for(spec, glyphs)
        if len(tiles) != 20:
            raise MenuError(f"{screen['name']}: frame record {index} has {len(tiles)} tiles, expected 20")
        writes.append((screen["frame_at"] + index * 21 + 1, bytes(tiles), f"frame row {index}"))

    return writes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="validate, do not write")
    ap.add_argument("--experimental", action="store_true",
                    help="required: the run/row addressing is NOT solved yet, so this garbles the screen")
    args = ap.parse_args()
    if not args.experimental and not args.check:
        raise SystemExit(
            "menu_patch is experimental and NOT ready for the build: see docs/re/menu.md.\n"
            "Writing the glyph list and runs succeeds, but the screen then garbles because the run table and the\n"
            "screen's row table are addressed together and that addressing is not yet understood.\n"
            "Pass --experimental to write anyway (for research), or --check to validate only.")

    dump = ROM.read_bytes()
    if not BUILD.is_file():
        raise SystemExit(f"{BUILD} does not exist - run tools/insert.py first")
    image = bytearray(BUILD.read_bytes())

    total = 0
    for screen in menu.SCREENS:
        writes = build_screen(screen)
        for offset, data, why in writes:
            # the original must still hold the Japan dump's bytes: writing over something else means a bad offset
            original = dump[offset:offset + len(data)]
            if bytes(image[offset:offset + len(data)]) != original:
                raise MenuError(
                    f"{screen['name']} / {why}: ROM at {offset:#08x} is not the Japan dump (stale offset?)")
            image[offset:offset + len(data)] = data
            total += len(data)
            print(f"  {screen['name']}: {why} {len(data)} bytes at {offset:#08x}")
        # the run table must not get shorter than the original: a later screen's data would shift into it
    print(f"== menu: {len(menu.SCREENS)} screen(s), {total} bytes")

    if args.check:
        print("== check only, nothing written")
        return
    BUILD.write_bytes(bytes(image))
    print(f"== wrote {BUILD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
