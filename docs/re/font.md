# Font and screen layout

State: **partly verified**. The dialogue font, text box geometry, the visible text of the first three prologue pages
and the logo are read off the running game; the code -> glyph order (which byte draws which glyph) is still open - see
`text.md`.

**The dialogue renderer is no longer the 8x8 tile engine described below.** Since the VWF landed (D25, `docs/re/vwf.md`)
each line is 16 cells of 8 px = 128 px, ~30 characters at m3x6's 4.15 px advance, and the engine's "12 double-width
glyphs / 16 glyphs per line" figures are history. The tile ids still restart at `E0` per line.

## Screen

- 160x144, CGB. `LCDC=0xC7` in text scenes: BG on, window on, tiles `0x8000` unsigned, BG map `0x9C00`, OBJ off.
  **verified** (emulator register read).
- The dialogue box is a 20x5 tile window at BG rows 13-17: row 13 top border (`05 0F..0F 06`), row 17 bottom border,
  rows 14 and 16 hold the two text lines, row 15 empty. Text starts at column 2. **verified** (tile map dump,
  `tools/research/vram_text.py`, `tools/research/vramtext2.py`).
- **A line is 16 cells of 8 px = 128 px** starting at x=16 (the VWF's field): the tiles `0xE0..0xEF` for line 1 and
  `0xF0..0xFF` for line 2, which is all of VRAM text space there is. At m3x6's 4.15 px advance that is ~30 characters;
  the engine's own wrap counts *cells*, not characters (`docs/re/vwf.md`).
- A "next page" arrow (`▽`) appears at the bottom-right of the box when more text waits; it is drawn from a tile, not
  from the text stream.

## Dialogue font (pre-VWF history)

- Glyph tiles are 8x8 and live at VRAM tile indices `0xE0..` in the middle of the sheet; the prologue's visible
  characters come from that run, and `0xF8..0xFF` are the "HP", "T", "P", digits `0-9` and `:` of the status row
  that shares the sheet. **verified** (glyph bitmaps cut from the frame).
- The sheet continues with box-drawing pieces (`─│┐└├┼┤`), `*`, `/`, digits and `:`. **verified** (tile render).
- Glyphs are drawn at full 8 px width plus a 1 px gap, so a row is 12 characters. **guess** on the gap.
- With the VWF the 8x8 sheet at bank `0x2A` is only used for records the renderer does not own; the composer draws from
  its own tables in bank 5 (`tools/vwf_patch.py`).

## Prologue, page by page (read from frames - verified text)

| Page | Line 1 | Line 2 |
|---|---|---|
| 1 | ・・・子供には、おおきな | かわのうせいが あります。 |
| 2 | ・・・子供は、おやの | こうどうに まなび… |
| 3 | うまれたときは だれもが てんし | ・・・まっしろな こころです。 |
| 4 | やがて、その こころは… (captured, `work/pages/page4.png`) | |

The prologue is a bedtime-story frame: two children asleep on paper boats, and a narrator telling how a child is born
white-hearted and learns from its parents' backs. That framing matters for the narration's voice (`glossary.md`).

Tile runs per page make the mapping checkable: page 1 line 1 uses tiles `E0..EB`, line 2 `EC..F7`; page 2 line 1 is
10 glyphs (`E0..E9`), line 2 12 glyphs (`EA..F5`); page 3 line 1 is 12 glyphs (`E0..EB`), line 2 (`F0..FB`). One byte
per glyph, no gaps, and the run restarts at `E0` on every page - the text engine re-renders from a per-page buffer.

## Reaching a page (do this exactly, or the read is wrong)

Use `tools/research/nd.py` (`open_prologue`, `prologue_page`, `settle`) - never a fixed frame count. A press is
swallowed while the page is still typing, which silently re-reads the previous page; that is what corrupted an earlier
kana reading. `tools/research/page_probe.py N` walks pages 1..N and prints each page's tile run, so a regression shows
up as a changed run.

## Where the glyphs come from, and moving the sheet

Every text tile is copied out of ROM bank **0x2A** by the display-list executor at bank 0 `0x15F8`:

```
15F8  3E 2A      LD A,2A        <- the only thing pinning the font to bank 0x2A
15FA  EA 00 21   LD (2100),A    <- MBC5 ROM bank select (low 8 bits)
15FD  2A 5F      record: dest, then src hi/lo, then the bytes
```

One byte at `0x15F9` redirects it, and `tools/research/font_bank_test.py` proves the redirection on two scenes - the
prologue and the Sylph boss battle reached through the player's own save. With the sheet duplicated into bank `0x80`
and that byte patched, every frame is byte-identical; zeroing the sheet *inside 0x80* blanks the text, which is the
control that rules out a no-op patch. The same test shows the ROM can grow to **4 MB** (header `0x07`) with nothing
changing on screen, and hooking `0x1607` (where `HL` holds a record's source) shows every read landing inside the 4 KB
sheet at `0x190B..0x290B` - so nothing else in bank 0x2A is used on those paths.

For the VWF that means the sheet is **not** confined to the 321-byte gap: a fresh bank holds 8 bytes a glyph (392 bytes
for 49 glyphs, 2 KB for all 256 codes) with room for the renderer's own code beside it.
