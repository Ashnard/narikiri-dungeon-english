"""menu_patch.py: write the translated menu screens from script/menu.py into the built ROM.

Menu screens are drawn from their own tables, not from 0x00-terminated dialogue strings (docs/re/menu.md), so
`insert.py` cannot see them. This applies them after the text, with the same philosophy as the rest of the build: every
target is validated against the Japan dump before it is written, and a rule violation aborts instead of producing a
half-patched ROM.

What it writes, per screen:
  1. the glyph list (character codes, space-padded to its original slot count so its length never changes);
  2. the run table, then **re-points** the display list at the runs' new absolute addresses (runs grow when English is
     longer, so every later run moves);
  3. the `LD HL,<run>` immediates for the runs that are drawn by code instead of by the display list;
  4. the frame rows that carry text (the status screen's bottom bar).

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
BANK = 0x4000              # the switchable window; a file offset converts with bank + (addr - 0x4000)


class MenuError(Exception):
    pass


def win(offset):
    """File offset -> the 16-bit address the code sees when its bank is mapped at 0x4000."""
    return BANK + (offset % 0x4000)


def tiles_for(spec, glyphs, base=GLYPH_BASE):
    if isinstance(spec, str):
        out = []
        for ch in spec:
            if ch not in glyphs:
                raise MenuError(f"character {ch!r} is not in the glyph list {glyphs!r}")
            out.append(base + glyphs.index(ch))
        return out
    if isinstance(spec, (list, tuple)):
        return [int(v) for v in spec]
    raise MenuError(f"unsupported spec {spec!r}")


def frame_tiles(spec, glyphs, base=GLYPH_BASE):
    tiles = []
    for token in spec.split():
        if len(token) == 1 and token in (glyphs or ""):
            tiles.append(base + glyphs.index(token))
        elif len(token) == 2:
            tiles.append(int(token, 16))
        else:
            raise MenuError(f"frame token {token!r} is neither a glyph nor a two-digit hex tile")
    return tiles


def _frame_writes(screen, base):
    out = []
    for index, spec in screen.get('frame', {}).items():
        tiles = frame_tiles(spec, None, base) if isinstance(spec, str) else []
        if len(tiles) != 20:
            raise MenuError(f"{screen['name']}: frame record {index} has {len(tiles)} tiles, expected 20")
        out.append((screen['frame_at'] + index * 21 + 1, bytes(tiles), f"frame row {index}"))
    return out


def _extra_writes(screen, base):
    """The `raw` (count-prefixed run) and `tiles` (bare tile array) rewrites, shared by both screen shapes."""
    out = []
    dump = ROM.read_bytes()
    for offset, old, spec, why in screen.get("raw", []):
        tiles = frame_tiles(spec, None, base)
        payload = bytes([len(tiles), *tiles])
        # Compare against the Japan dump, not just the length: an offset that lands mid-run still has the right length
        # but the wrong bytes, and writing there silently corrupts the neighbouring text (round 24).
        if dump[offset:offset + len(old)] != old:
            raise MenuError(f"{screen['name']} / {why}: {offset:#08x} holds "
                            f"{dump[offset:offset + len(old)].hex(' ')}, expected {old.hex(' ')}")
        out.append((offset, payload, f"raw {why}"))
    for offset, old, spec, why in screen.get("tiles", []):
        tiles = frame_tiles(spec, None, base)
        payload = bytes(tiles)
        if len(payload) != len(old):
            raise MenuError(f"{screen['name']} / {why}: {len(tiles)} tiles but the row is {len(old)} tiles")
        out.append((offset, payload, f"tiles {why}"))
    return out


def _apply_glyph_remap(screen):
    """Move selected glyphs to other tiles and trim the relocated list.

    `glyph_remap` maps old tile -> new tile; the glyph byte at the old list slot is copied to the new
    slot, and every run's tile bytes are remapped. `glyph_end` truncates the list at that tile. The
    status-detail page uses this to keep its appended letters off the party-name tiles 0xDB..0xDF.
    """
    remap = screen.get("glyph_remap")
    if not remap:
        return screen
    s = dict(screen)
    base = s["base"]
    raw = bytearray(s["raw_glyphs"])
    for old, new in remap.items():
        oi = old - base + 3
        ni = new - base + 3
        if 0 <= oi < len(raw) and 0 <= ni < len(raw):
            raw[ni] = raw[oi]
    end = s.get("glyph_end")
    if end is not None:
        raw = raw[:end - base + 4]
    s["raw_glyphs"] = bytes(raw)
    remapped = []
    for addr, old, spec, why in s.get("raw", []):
        parts = []
        for tok in spec.split():
            value = int(tok, 16)
            parts.append(f"{remap.get(value, value):02X}")
        remapped.append((addr, old, " ".join(parts), why))
    s["raw"] = remapped
    return s


def build_screen(screen):
    """Return [(offset, bytes, why)] for one screen, fully validated."""
    screen = _apply_glyph_remap(screen)
    base = screen.get("base", GLYPH_BASE)

    # A relocated screen: the glyph list is copied to free space with extra slots appended, and the single immediate
    # that points at it is re-pointed. Used when a page packs its words too tightly for slot edits.
    if "relocate" in screen:
        new_at, ref = screen["relocate"]
        codes = bytes(screen["raw_glyphs"]) + b"\x00"
        addr = win(new_at)
        return [
            (new_at, codes, f"relocated glyph list ({len(codes) - 1} slots)"),
            (ref, bytes([addr & 0xFF, addr >> 8]), "upload call re-pointed at the relocated list"),
        ] + _frame_writes(screen, base) + _extra_writes(screen, base)

    glyphs = screen["glyphs"]
    slots = screen["glyph_slots"]
    if len(glyphs) > slots:
        raise MenuError(f"{screen['name']}: {len(glyphs)} glyphs in {slots} slots")
    if slots > MAX_SLOTS:
        raise MenuError(f"{screen['name']}: {slots} slots, the uploader's window is {MAX_SLOTS}")
    if len(set(glyphs)) != len(glyphs):
        raise MenuError(f"{screen['name']}: duplicate character in the glyph list")
    for ch in glyphs:
        if ch not in insert.ENGLISH:
            raise MenuError(f"{screen['name']}: glyph {ch!r} is not a verified English character")

    writes = []

    # 1. glyph list, padded to the original slot count
    padded = glyphs + " " * (slots - len(glyphs))
    codes = bytes(insert.ENGLISH[ch] for ch in padded) + b"\x00"
    writes.append((screen["glyphs_at"], codes, "glyph list"))

    # 2. runs, recording where each one lands (a page may have no runs at all - its text can live entirely in a frame row)
    stream = bytearray()
    addresses = []
    for spec in screen.get("runs") or []:
        tiles = tiles_for(spec, glyphs, base)
        if not tiles:
            raise MenuError(f"{screen['name']}: empty run {spec!r}")
        if len(tiles) > 0xFF:
            raise MenuError(f"{screen['name']}: run {spec!r} is too long")
        addresses.append(win(screen["runs_at"] + len(stream)))
        stream += bytes([len(tiles), *tiles])
    if stream:
        if screen["runs_at"] + len(stream) > screen["glyphs_at"]:
            raise MenuError(f"{screen['name']}: runs ({len(stream)} bytes) would overrun the glyph list")
        writes.append((screen["runs_at"], bytes(stream), f"runs ({len(stream)} bytes)"))

    # 3. re-point the display list at the new run addresses (5-byte records: 01 <dst16> <src16>)
    for i, run_index in enumerate(screen.get("list_runs") or []):
        rec = screen["display_list"] + i * 5
        addr = addresses[run_index]
        writes.append((rec + 3, bytes([addr & 0xFF, addr >> 8]), f"display-list src -> run {run_index}"))

    # 4. immediates for the runs drawn by code
    for offset, run_index in zip(screen.get("code_refs") or [], screen.get("code_runs") or []):
        addr = addresses[run_index]
        writes.append((offset, bytes([addr & 0xFF, addr >> 8]), f"code ref -> run {run_index}"))

    # 5. frame rows that carry text
    for index, spec in screen.get("frame", {}).items():
        tiles = frame_tiles(spec, glyphs, base) if isinstance(spec, str) else tiles_for(spec, glyphs, base)
        if len(tiles) != 20:
            raise MenuError(f"{screen['name']}: frame record {index} has {len(tiles)} tiles, expected 20")
        writes.append((screen["frame_at"] + index * 21 + 1, bytes(tiles), f"frame row {index}"))

    # 6. raw run rewrites at a fixed address: a count-prefixed tile run that is not part of a stream, so its length
    #    must stay the same and the old bytes are checked before writing.
    for offset, old, spec, why in screen.get("raw", []):
        tiles = frame_tiles(spec, glyphs, base)
        payload = bytes([len(tiles), *tiles])
        if payload != old:
            if len(payload) != len(old):
                raise MenuError(f"{screen['name']} / {why}: {len(tiles)} tiles but the run holds {old[0]}")
        writes.append((offset, payload, f"raw {why}"))

    # 7. bare tile arrays at a fixed address: a row stored as tiles only, with no count prefix (the title menu's
    #    entries are like this, each closed by a control byte that must not move).
    for offset, old, spec, why in screen.get("tiles", []):
        tiles = frame_tiles(spec, glyphs, base)
        payload = bytes(tiles)
        if len(payload) != len(old):
            raise MenuError(f"{screen['name']} / {why}: {len(tiles)} tiles but the row is {len(old)} tiles")
        writes.append((offset, payload, f"tiles {why}"))

    # 8. single-byte code patches that make room for the English (e.g. narrowing a numeric field)
    for offset, expected, new, why in screen.get("patches", []):
        if ROM.read_bytes()[offset] != expected:
            raise MenuError(f"{screen['name']}: patch {offset:#08x} expected {expected:#04x} (ROM says "
                            f"{ROM.read_bytes()[offset]:#04x}) - {why}")
        writes.append((offset, bytes([new]), f"code patch: {why}"))

    return writes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="validate, do not write")
    args = ap.parse_args()

    dump = ROM.read_bytes()
    if not BUILD.is_file():
        raise SystemExit(f"{BUILD} does not exist - run tools/build.py first")
    image = bytearray(BUILD.read_bytes())

    total = 0
    for screen in menu.SCREENS:
        for offset, data, why in build_screen(screen):
            # The target must still hold the Japan dump's bytes. A stale offset would otherwise scribble on real data.
            original = dump[offset:offset + len(data)]
            if bytes(image[offset:offset + len(data)]) != original:
                raise MenuError(f"{screen['name']} / {why}: {offset:#08x} is not the Japan dump (stale offset?)")
            image[offset:offset + len(data)] = data
            total += len(data)
            print(f"  {screen['name']}: {why} {len(data)} bytes at {offset:#08x}")

    print(f"== menu: {len(menu.SCREENS)} screen(s), {total} bytes")

    # In-place byte edits that are neither a glyph list nor a row: the ã¯ã„/ã„ã„ãˆ pair lives in the shared UI list's
    # character codes plus four row cells (script/menu.py carries the measurements). Same rule as everything else - the
    # old bytes must match the Japan dump and the build must still hold them untouched.
    for offset, old, new, why in menu.BYTES:
        if dump[offset:offset + len(old)] != old:
            raise MenuError(f"byte edit {why}: {offset:#08x} holds {dump[offset:offset + len(old)].hex(' ')}, "
                            f"expected {old.hex(' ')}")
        if len(new) != len(old):
            raise MenuError(f"byte edit {why}: {len(new)} new bytes for {len(old)} old")
        if bytes(image[offset:offset + len(old)]) != old:
            raise MenuError(f"byte edit {why}: build at {offset:#08x} is not the Japan dump (stale offset?)")
        image[offset:offset + len(old)] = new
        total += len(new)
        print(f"  byte edit {why}: {old.hex(' ')} -> {new.hex(' ')} at {offset:#08x}")

    for offset, old, text, why in menu.LITERALS:
        if dump[offset:offset + len(old)] != old:
            raise MenuError(f"literal {why}: {offset:#08x} does not match the Japan dump")
        codes = bytes(insert.ENGLISH[ch] for ch in text)
        if len(codes) != len(old):
            raise MenuError(f"literal {why}: {text!r} is {len(codes)} glyphs, the box has {len(old)}")
        if bytes(image[offset:offset + len(old)]) != old:
            raise MenuError(f"literal {why}: build at {offset:#08x} is not the Japan dump (stale offset?)")
        image[offset:offset + len(old)] = codes
        total += len(codes)
        print(f"  literal {why}: {text!r} at {offset:#08x}")
    print(f"== menu: {len(menu.LITERALS)} literal(s), total {total} bytes")

    if args.check:
        print("== check only, nothing written")
        return
    BUILD.write_bytes(bytes(image))
    print(f"== wrote {BUILD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

