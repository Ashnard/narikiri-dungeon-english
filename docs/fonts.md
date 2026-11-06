# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

Current state: **no font files yet.** The game ships its own 8x8 font in the ROM (dialogue glyphs at VRAM tiles
`0xE0..`, see `docs/re/font.md`), and the translation so far assumes it stays in place rather than introducing a new
sheet. If the glyph budget turns out to need new characters (e.g. a different apostrophe), the replacement sheet goes
here with its source and licence before it is used.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| - | - | - | - | - | - |

Notes on candidates (none chosen):
- The in-ROM font is Namco's; reusing and redrawing individual glyphs for extra characters is the same risk profile as
  the translation itself (D2/D3 in `docs/decisions.md`), and is what the original game's font already does.
- A drawn-for-this-project 8x8 sheet (MIT, like the repo) would avoid the question entirely; it would cost a tile budget
  check against the VRAM layout.
