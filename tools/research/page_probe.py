"""page_probe.py: deterministic prologue page walk that proves the page indexing (and re-reads glyphs).

Prints,for pages 1..N: the 12-tile id run of line 1, the page's text as decoded by an optional .tbl, and writes a
PNG per page into work/pages/. Two consecutive runs must produce identical output; that is the regression check for
the swallowed-A bug (docs/re/font.md).
"""
import sys
from pathlib import Path

from PIL import Image

import nd

OUT = nd.ROOT / "work" / "pages"


def main():
    pages = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    OUT.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator()
    nd.open_prologue(pb)
    for p in range(1, pages + 1):
        tiles1 = nd.prologue_page(pb, p)
        img = pb.screen.image
        img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(OUT / f"page{p}.png")
        line1 = tiles1[:12]
        line2 = nd.text_tiles(pb, rows=(16,))
        print(f"page {p}: line1 tiles {' '.join(f'{t:02X}' for t in line1)}")
        if line2:
            print(f"        line2 tiles {' '.join(f'{t:02X}' for t in line2)}")
    pb.stop(save=False)
    print("screens in", OUT)


if __name__ == "__main__":
    main()
