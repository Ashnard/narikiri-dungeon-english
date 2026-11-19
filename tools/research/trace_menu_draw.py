"""trace_menu_draw.py: dynamic draw trace of the pause-menu screens.

Loads the gameplay state, opens the pause menu with B and walks every page, hooking the font-upload routine
(bank 0 `0x0959`) to learn which glyph list each screen uploads, then decoding the background map through that list.
A map cell whose tile falls in the list's range is a character the screen is drawing, so a kana character there is
Japanese the player can see - reported with the page it appears on and its row.

    python -X utf8 tools/research/trace_menu_draw.py [--pages 9]
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(HERE))

import charmap_solved as cs  # noqa: E402
import text_census as tc  # noqa: E402
import nd  # noqa: E402

UPLOAD = 0x0959
MAP = 0x9800
BANK4 = 0x10000
STATE = ROOT / 'work' / 'states' / 'gameplay_en.state'


def read_list(rom: bytes, hl: int):
    off = BANK4 + (hl - 0x4000)
    head = rom[off:off + 3]
    if len(head) < 3 or head[1] != 0x01:
        return None
    base = head[0] + head[2]
    codes, i = [], off + 3
    while rom[i] != 0x00 and len(codes) < 96:
        codes.append(rom[i])
        i += 1
    return base, codes


def decode(pb, base: int, codes: list) -> list[str]:
    rows = []
    for row in range(18):
        line = []
        for col in range(20):
            tile = pb.memory[MAP + row * 32 + col]
            slot = tile - base
            line.append(cs.CMAP.get(codes[slot], '?') if 0 <= slot < len(codes) else ' ')
        rows.append(''.join(line))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--pages', type=int, default=9)
    ap.add_argument('--submenus', type=int, default=0, help='cursor positions to enter with A')
    ap.add_argument('--state', default=str(STATE))
    args = ap.parse_args()

    build = ROOT / 'build' / 'topnd_en.gbc'
    rom = build.read_bytes()
    pb = nd.new_emulator(build)
    with open(args.state, 'rb') as f:
        pb.load_state(f)
    nd.settle(pb)
    pb.screen.image.save(ROOT / 'work' / 'menu_page_start.png')

    uploads = []
    pb.hook_register(0x00, UPLOAD, lambda ctx: uploads.append(pb.register_file.HL), None)

    nd.press(pb, 'b')
    nd.settle(pb)
    print(f'pause menu opened; uploads seen: {len(uploads)}')

    def screen(label: str) -> None:
        """Decode what the map currently shows through the list the screen uploaded."""
        if not uploads:
            print(f'{label}: no upload seen')
            return
        got = read_list(rom, uploads[-1])
        if not got:
            print(f'{label}: upload {uploads[-1]:#06x} is not a glyph list')
            return
        base, codes = got
        grid = decode(pb, base, codes)
        text = '\n'.join(grid)
        kana = [ch for ch in text if tc.is_japanese(ch)]
        body = ' / '.join(line.strip() for line in grid if line.strip())
        print(f'{label}: list {uploads[-1]:#06x} base {base:#04x} {len(codes)} slots  kana {len(kana)}')
        print(f'   {body[:150]}')
        if kana:
            for row, line in enumerate(grid):
                if any(tc.is_japanese(ch) for ch in line):
                    print(f'   row {row:2d} |{line.rstrip()}|')

    screen('menu page 0')
    if args.submenus:
        # Walk from one row to the next in a single open menu. Reopening after each submenu is unreliable on
        # this state: the second B may close the pause menu rather than reopen it, leaving the old list pointer
        # paired with ordinary room tiles. Returning with B and advancing once keeps each capture on a live page.
        for offset in range(args.submenus):
            nd.press(pb, 'a')
            nd.settle(pb)
            pb.screen.image.save(ROOT / 'work' / f'submenu_{offset}.png')
            screen(f'submenu at cursor {offset}')
            nd.press(pb, 'b')
            nd.settle(pb)
            if offset + 1 < args.submenus:
                nd.press(pb, 'down')
                nd.settle(pb)
    pb.stop(save=False)
    return 0


if __name__ == '__main__':
    sys.exit(main())
