"""screen_glyphs.py: cut individual 8x8 glyphs out of the rendered screen and print them as ASCII art.

Reading the font off the frame is the one ground truth that needs no assumptions: what the player sees.
Each printed glyph carries its screen cell (row, col) and BG tile id, so it can be tied to a code.

    screen_glyphs.py <rom> <name> <row> <col0> <col1> [--page N] [--wait FRAMES]

Page handling (this used to produce wrong readings): pressing START on the first menu item enters the prologue and
an `a` press advances one page.  `--page N` (1-based) presses `a` N-1 times, so page 1 is the default and page 2 is
`--page 2`.  An empty text box or a box still animating is caught and refused instead of being read.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work" / "screenglyphs"
OUT.mkdir(parents=True, exist_ok=True)


def tick(pb, n):
    for _ in range(n):
        pb.tick(1, True)


def press(pb, button, hold=6, wait=40):
    pb.button_press(button)
    tick(pb, hold)
    pb.button_release(button)
    tick(pb, wait)


def box_tiles(pb, rows=(14, 16), cols=range(2, 14)):
    """BG tile ids of the two text lines, or None if the box is not populated."""
    tm = pb.tilemap_background
    out = []
    for r in rows:
        out.extend(tm.tile_identifier(c, r) for c in cols)
    blank = {0x100, 0x00}
    return None if all(t in blank for t in out) else out


def settle(pb, max_rounds=80, step=10):
    """Wait until the dialogue box stops changing. Returns the final tile row, or None if it never populated.

    Text types out glyph by glyph, so a read taken too early (or after the wrong number of A presses) silently
    returns a half-drawn or stale page - the bug that produced the wrong kana readings in docs/re/text.md.
    """
    prev, stable, cur = None, 0, None
    for _ in range(max_rounds):
        tick(pb, step)
        cur = box_tiles(pb)
        if cur is not None and cur == prev:
            stable += 1
            if stable >= 3:
                return cur
        else:
            stable = 0
        prev = cur
    return cur


def parse_opts(argv):
    """Split 'a b --page 2 c' into ('a b c', {'page': '2'})."""
    rest, opts = [], {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            opts[a[2:]] = argv[i + 1] if i + 1 < len(argv) else ""
            i += 2
        else:
            rest.append(a)
            i += 1
    return rest, opts


def hero_page(pb, n):
    """Show prologue page `n` (1-based) by pressing A n times from the opening page, at the title only.

    Timing matters: A is only accepted once the current page has finished typing, so a 60-frame press sometimes
    lands early and is swallowed.  Waiting for the box to settle before each press (not between presses) is what
    makes this reproducible.
    """
    settle(pb)
    for i in range(n):
        before = box_tiles(pb)
        press(pb, "a", wait=0)
        # wait for the next page: the box either changes or disappears (scene change)
        for _ in range(60):
            tick(pb, 10)
            if box_tiles(pb) != before:
                break
        settle(pb)


def main():
    args, opts = parse_opts(sys.argv[1:])
    rom = Path(args[0])
    name = args[1]
    row = int(args[2], 10)
    col0, col1 = int(args[3], 10), int(args[4], 10)
    page = int(opts.get("page", "1"))
    wait = int(opts.get("wait", "120"))

    d = OUT / name
    d.mkdir(exist_ok=True)
    pb = PyBoy(str(rom), window="null", sound_emulated=False)
    pb.set_emulation_speed(0)
    tick(pb, 3200)
    press(pb, "start", wait=80)
    press(pb, "a")                      # start menu item 1 -> the prologue opens on page 1
    hero_page(pb, page)
    tick(pb, wait)

    tiles = settle(pb)
    if tiles is None:
        pb.screen.image.resize((480, 432), Image.NEAREST).save(d / "shot_empty.png")
        pb.stop(save=False)
        raise SystemExit(f"page {page}: dialogue box is empty (see {d / 'shot_empty.png'}) - wrong page?")

    img = pb.screen.image
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(d / "shot.png")
    arr = np.asarray(pb.screen.ndarray)
    tm = pb.tilemap_background
    lines = [f"page {page} row {row}"]
    for col in range(col0, col1):
        tile = tm.tile_identifier(col, row)
        cell = arr[row * 8:(row + 1) * 8, col * 8:(col + 1) * 8, :3].mean(axis=2)
        art = ["".join("#" if p < 128 else "." for p in cellline) for cellline in cell]
        lines.append(f"col {col:2d} tile {tile:02X}")
        lines.extend(art)
        lines.append("")
    (d / f"page{page}_row{row}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    pb.stop(save=False)


if __name__ == "__main__":
    main()
