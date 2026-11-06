"""nd.py: shared helpers for driving Narikiri Dungeon in PyBoy (headless).

The game types text out glyph by glyph and only accepts A when a page is finished, so any script that presses
buttons on a fixed timer silently loses presses - that bug produced wrong glyph readings once already
(docs/re/font.md). Every helper here waits for the screen/state to settle instead of counting frames.

Run under the runtime interpreter with PyBoy on PYTHONPATH (see tools/research/README.md).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
TEXT_ROWS = (14, 16)          # BG rows holding the two dialogue lines (docs/re/font.md)
TEXT_COLS = range(2, 14)      # 12 glyphs per line
BLANK_TILES = {0x100, 0x00}


def boot(pb, frames=3200):
    for _ in range(frames):
        pb.tick(1, True)


def press(pb, button, hold=6, wait=0):
    pb.button_press(button)
    for _ in range(hold):
        pb.tick(1, True)
    pb.button_release(button)
    for _ in range(wait):
        pb.tick(1, True)


def text_tiles(pb, rows=TEXT_ROWS, cols=TEXT_COLS):
    """Tile ids of the dialogue box, or None when the box is blank.

    WARNING: this cannot tell a dialogue window from the map. Rows 14 and 16 are ordinary background rows when no
    window is drawn, and in any real room they hold map tiles, so `text_tiles(...) is not None` does not mean "a
    message box is open". A probe that used it as an open/closed test concluded the opening never ended and walked
    through 140 A presses; the truth was that control had returned long before. Use `window_open()` for that question.

    It IS still correct for reading the visible text of a page, which is what it was written for (using the prologue,
    where those rows really are the window).
    """
    tm = pb.tilemap_background
    out = []
    for r in rows:
        out.extend(tm.tile_identifier(c, r) for c in cols)
    return None if all(t in BLANK_TILES for t in out) else out


# There is deliberately no window_open() helper. Two attempts (row 13 + row 17 border counting, then row 17 alone) each
# returned True both with a message showing and after the message was gone, because the border tiles (0x81, 0x05, 0x06,
# 0x0F) are also ordinary map tiles. Detecting the window needs a property that maps do not share - the window's own
# tile map / LCDC bit at that moment, or a RAM flag in the text engine. Until that is found, "is a box open" cannot be
# answered from the tile map, and probes must use a fixed press count instead.


def settle(pb, max_rounds=100, step=10, need=3):
    """Tick until the dialogue box stops changing. Returns the final tile list."""
    prev, stable, cur = None, 0, None
    for _ in range(max_rounds):
        for _ in range(step):
            pb.tick(1, True)
        cur = text_tiles(pb)
        if cur is not None and cur == prev:
            stable += 1
            if stable >= need:
                return cur
        else:
            stable = 0
        prev = cur
    return cur


def open_prologue(pb):
    """Title -> start menu -> prologue page 1, waiting for each screen to settle."""
    boot(pb)
    press(pb, "start")
    settle(pb)
    press(pb, "a")
    settle(pb)


def prologue_page(pb, page):
    """Show prologue page 1-based `page`. Call open_prologue first, or use this from a fresh boot."""
    if page < 1:
        raise ValueError("page is 1-based")
    cur = settle(pb)
    if cur is None:
        open_prologue(pb)
        cur = settle(pb)
    for _ in range(page - 1):
        before = text_tiles(pb)
        press(pb, "a")
        # a page can take a while to start typing: wait until the box differs, then settle
        for _ in range(80):
            for _ in range(10):
                pb.tick(1, True)
            if text_tiles(pb) != before:
                break
        cur = settle(pb)
        if cur is None:
            raise RuntimeError(f"page {page}: dialogue box went blank - the scene ended")
    return cur


def new_emulator(rom=ROM):
    from pyboy import PyBoy
    pb = PyBoy(str(rom), window="null", sound_emulated=False)
    pb.set_emulation_speed(0)
    return pb
