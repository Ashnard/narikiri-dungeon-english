"""preview_cached_page.py: show what a glyph-page patch WILL render, without re-walking the game.

A savestate restores VRAM, so a screen whose glyphs were uploaded earlier in the session keeps showing the OLD build's
tiles no matter what the ROM says - which makes code-drawn pages (the in-game confirm box, and anything else printed by
the interpreter) impossible to photograph after a patch. The page itself is cached, though, so writing the wanted font
glyphs into the page's VRAM tiles on a state that is one press away from the screen makes the screen render exactly what
the patched ROM would.

Measured on the in-game confirm box: its three page tiles are `D8 D9 DA` and the widget composes はい = `[g0][g1]`,
いいえ = `[g1][g1][g2]`, so `--tiles D8,D9,DA --bytes "59 20 4e"` renders `▶Y .... N` (docs/screenshots/25_*).

    python -X utf8 tools/research/preview_cached_page.py --state prebox --tiles D8,D9,DA --bytes "59 20 4e"
    python -X utf8 tools/research/preview_cached_page.py --state prebox --keys right --out yn_n

The output is a screenshot plus the map row the page occupies, with every cell identified against the font sheet at
`0xA990B + code*16` - measured, never inferred.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import nd  # noqa: E402

JP = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
FONT_SHEET = 0xA990B
OUT = ROOT / "work" / "yn"


def font_sheet():
    jp = JP.read_bytes()
    return {jp[FONT_SHEET + c * 16:FONT_SHEET + c * 16 + 16]: c for c in range(256)}


def write_glyph(pb, jp, tile_no, code):
    base = 0x8000 + tile_no * 16
    for i, b in enumerate(jp[FONT_SHEET + code * 16:FONT_SHEET + code * 16 + 16]):
        pb.memory[base + i] = b


def identify(pb, sheet, tile_no):
    raw = bytes(pb.memory[0x8000 + tile_no * 16:0x8000 + tile_no * 16 + 16])
    if raw == b"\x00" * 16:
        return "blank"
    code = sheet.get(raw)
    return cs.CMAP.get(code, f"<{code:02X}>") if code is not None else "?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="prebox", help="work/states/<name>.state - a state one press from the screen")
    ap.add_argument("--tiles", default=None, help="page tiles to overwrite, hex, comma separated")
    ap.add_argument("--bytes", default=None, help="glyph codes to put in those tiles, hex, space separated")
    ap.add_argument("--keys", nargs="*", default=[], help="keys to press after the first one")
    ap.add_argument("--rows", default="11", help="map rows to identify (comma separated)")
    ap.add_argument("--out", default="preview")
    ap.add_argument("--rom", default=str(ROOT / "build" / "topnd_en.gbc"))
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    sheet = font_sheet()
    jp = JP.read_bytes()
    pb = nd.new_emulator(Path(args.rom))
    with open(ROOT / "work" / "states" / f"{args.state}.state", "rb") as f:
        pb.load_state(f)
    for _ in range(10):
        pb.tick(1, True)

    if args.bytes and args.tiles:
        tiles = [int(t, 16) for t in args.tiles.split(",")]
        codes = [int(c, 16) for c in args.bytes.split()]
        if len(codes) > len(tiles):
            raise SystemExit("more codes than tiles")
        for tile_no, code in zip(tiles, codes):
            write_glyph(pb, jp, tile_no, code)
            print(f"tile {tile_no:02X} <- {code:02X} {cs.CMAP.get(code, '(blank)')}")
        for tile_no in tiles[len(codes):]:
            write_glyph(pb, jp, tile_no, 0x20)

    nd.press(pb, "a", hold=8, wait=320)
    pb.screen.image.save(OUT / f"{args.out}.png")
    print(f"shot -> {(OUT / (args.out + '.png')).relative_to(ROOT)}")

    scx = pb.memory[0xFF43]
    ox = scx // 8
    for part in args.rows.split(","):
        r = int(part)
        cells = [pb.memory[0x9800 + r * 32 + c] for c in range(32)]
        print(f"map row {r} (SCX={scx}, visible = map -{ox}):")
        print("  " + " ".join(f"{t:02X}" for t in cells))
        print("  " + " ".join(f"{identify(pb, sheet, t)[:2]:>2}" for t in cells))

    for i, k in enumerate(args.keys, 1):
        nd.press(pb, k, hold=8, wait=320)
        pb.screen.image.save(OUT / f"{args.out}_{i}_{k}.png")
        print(f"after {k}: shot -> {(OUT / f'{args.out}_{i}_{k}.png').relative_to(ROOT)}")
    pb.stop(save=False)


if __name__ == "__main__":
    main()
