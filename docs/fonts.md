# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

Current state: **the dialogue font is still the game's own 8x8 sheet** - the VWF renderer is written and verified but not
yet folded into `build/`. What *is* settled (D25, superseding D24's font line) is which font it uses: **m3x6 at 16 px**,
from the workspace's `fonts/` folder. Measured at 1:1 it holds **~30 glyphs a line** where the shipped font holds 16
(`docs/screenshots/49_g_pixuf_vs_m3x6.png` compares it in game against Pixuf, whose `G` reads as a `C`). The
measurement tool is `tools/research/font_survey.py`; `tools/research/vwf_mock.py` is the pen-positioning proof - its
1-byte advance table reproduces a single `draw.text` call **pixel for pixel**, so the ROM needs widths, not floating
point.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/Pixuf.ttf` (workspace) | erytau, v001.000 - https://www.dafont.com/pixuf.font | **CC0 1.0**. The author's own note on the download page: "Licensed under CC0, completely free for any purposes. Attribution isn't required (but appreciated)" | Yes, no conditions | VWF dialogue font, first choice. 4.58 px advance, 31 glyphs a line, 6 px caps | None - rasterised 1:1, no glyph redrawn |
| `fonts/m3x6.ttf` (workspace) | Daniel Linssen, v001.000 - https://managore.itch.io/m3x6 | **Free, attribution required.** The download carries no licence file and the name table holds only `Copyright DanielLinssen`, so the itch page's terms are the source of record | Yes, with the credit line | VWF dialogue font, alternative. 4.15 px advance, 34 glyphs a line, 6 px caps | None |

Credit lines for the release notes: `Pixuf by erytau (CC0)` and `m3x6 by Daniel Linssen`.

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

## Before a VWF release

- Capture the **m3x6 terms** (the itch page) next to the file, since the download does not include them.
- **Home bank.** Today the 4-byte nibble-packed 49-glyph font fits the 321-byte gap in bank `0x2A` that the display-list
  executor hard-codes (`ld a,0x2A` at `0x15F8`). An 8-byte-per-glyph VWF sheet does not, so either that immediate is
  repointed at a bank with room (the single most valuable check) or the sheet is nibble-packed like `make_font4`'s.
- **Glyph budget.** 49 glyphs covers A-Z, 0-9 and the punctuation the corpus uses; lowercase would be +26 and is not in
  the current corpus (D7 keeps the text uppercase).
