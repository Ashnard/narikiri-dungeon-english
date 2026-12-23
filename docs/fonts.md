# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

Current state (D61): **the main build uses two fonts drawn for this project**, both in `script/font_drawings.py`:

- **Bold** for menus, names and battle text. It keeps the thick left stems of the game's own Latin letters, but is narrow.
  Its numbers are the game's original ones.
- **Light** for dialogue: the same shapes with one-pixel stems.

To change a letter, edit its drawing and build. The build stops if a label, a name or a dialogue page no longer fits. Both
were drawn by hand and are under the project's own licence; the build reads no font file.

Up to RC4 the build used **Pixuf** (CC0): dialogue from RC1, menus in RC4. **m3x6** was the alternative (D24) and is not in any
build. The rest of this page is the survey that led to them. The measurement tool is `tools/research/font_survey.py`;
`tools/research/vwf_mock.py` is the pen-positioning proof - its 1-byte advance table reproduces a single `draw.text` call
**pixel for pixel**, so the ROM needs widths, not floating point.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/Pixuf.ttf` (workspace) | erytau, v001.000 - https://www.dafont.com/pixuf.font | **CC0 1.0**. The author's own note on the download page: "Licensed under CC0, completely free for any purposes. Attribution isn't required (but appreciated)" | Yes, no conditions | VWF dialogue font, first choice. 4.58 px advance, 31 glyphs a line, 6 px caps | None - rasterised 1:1, no glyph redrawn |
| `fonts/m3x6.ttf` (workspace) | Daniel Linssen, v001.000 - https://managore.itch.io/m3x6 | **Free, attribution required.** The download carries no licence file and the name table holds only `Copyright DanielLinssen`, so the itch page's terms are the source of record | Yes, with the credit line | VWF dialogue font, alternative. 4.15 px advance, 34 glyphs a line, 6 px caps | None |

Credit line for the release notes of RC1 to RC4: `Pixuf by erytau (CC0)`. If m3x6 is ever used: `m3x6 by Daniel Linssen`, and save the
terms from its itch page next to the file, since the download does not include them.

## Upper and lower case, and menus (2026-12-22)

`tools/research/font_mock.py` draws the candidates over real screens and wraps 1,495 dialogue lines (128 px, then 120 px).
Mixed case was made by a rough rule, so the page counts are estimates.

| Font | Letters a line, capitals | Letters a line, mixed case | Pages against Pixuf capitals (RC3) |
|---|---|---|---|
| **Pixuf** | 33.4 | **38.5** | **-11 %** in mixed case |
| m3x6 | 31.1 | 32.0 | +2 % |
| Micro Pixel | 27.4 | 33.3 | -1 % |
| Undead Pixel 8 | 26.5 | 28.3 | +11 % |
| Blocky Pixel (small capitals) | 27.4 | 27.4 | +14 % |

- m5x7 needs 9 px rows (7 up, 2 down), so it does not fit. Probly8Denser (OFL 1.1) was not downloaded or measured.
- A narrow font alone gains nothing in menus: they draw one tile per letter. Labels must be drawn into shared tiles, as
  `tools/floor_item_vwf.py` already does for floor items. In Pixuf `Equipment` fits the 5 tiles that hold `EQUIP` now.
- RC4 used upper and lower case Pixuf for dialogue (D56) and menus (D57): a-z on codes `0x61`-`0x7A`, text one pixel higher so
  the tails of g, j, p, q, y and the comma fit. In menus it left the wide cells looking empty, which led to D61.

## Measured 2026-11-08

`tools/research/font_survey.py` sweeps every TTF in `fonts/`, keeps only the pixel sizes where it renders **1-bit crisp**
with **5-7 px caps** (an 8 px glyph tile), and reports the **advance** - the pen step, which is what sets the line
length. `tools/research/vwf_mock.py` then wraps the whole dialogue corpus with each font's advance table:

| Font | cap | advance | glyphs/line | pages* | vs 16/line |
|---|---|---|---|---|---|
| **m3x6** 16 px | 6 | 4.15 | **34** | 4236 | −27 % |
| **Pixuf** 8 px | 6 | 4.58 | 31 | 4171 | −28 % |
| Blocky Pixel 12 px | 7 | 4.96 | 29 | 4384 | −24 % |
| Micro Pixel 9 px | 5 | 4.96 | 29 | 4384 | −24 % |
| Chibi Mono 11 px | 5 | 5.00 | 28 | 4508 | −22 % |
| Undead Pixel 8 px | 6 | 5.23 | 27 | 4425 | −24 % |
| Canned Pixels 10 px | 7 | 5.88 | 24 | 4596 | −21 % |
| Pixel Sans 11 px | 7 | 5.92 | 24 | 4611 | −20 % |
| *shipped ROM font* | 7 | 9.00 | 16 | 5792 | - |

\*`ceil(lines/2)` per message over all 3587 rows of `script/translations.txt` (119 230 glyphs), with the authored `|`
page breaks reflowed away.

## Why these two and not the rest

- They are the **only two in the library that both gain ~2x capacity and are permissively licensed**. m3x6 holds the
  most text per line; Pixuf is CC0 with no conditions at all, which is why it is first.
- **Blocky Pixel** (CC0) is the best-looking alternative - it keeps the shipped 7 px cap height - but it costs 2-5
  characters a line for that extra pixel of height.
- **The 4 px packed route is out, not unlucky**: at a 4 px advance a **W cannot be drawn**. Squeezing every shortlisted
  font into 4 px collapsed W into U or L in all five tested, which is a glyph-design limit rather than a font choice.
- **The Not Jam family** is CC0 but useless here: the Mono faces advance 8 px (no gain at all) and the UI/Serif/Play
  faces are 8-12 px caps, out of range for an 8 px tile.
- **`condensed-font-pack`** (workspace root) is 3-4 px ink but still an 8 px advance, so a straight swap only makes the
  letters smaller; it is also **CC BY-ND**, and re-encoding its PNG into GB tiles is a derivative work. It was the
  earlier spike's source and the user accepted that risk, but it is not needed now.
- **`fonts/zeldadxt.ttf`** is Ænigma Fonts, "all rights reserved" - it must never be shipped.
- **`fonts/NarrowPixel.ttf`** is a vector font: it never renders crisp at a usable size.
