# The VWF blitter: design

Goal: draw dialogue with per-glyph advances (Pixuf first, m3x6 as the alternative - D24) instead of one 8x8 tile per
character, so a line holds ~27 characters instead of 16. **No part of this is in the build yet**; this file is the
design the code is written against, and it is updated as each stage lands.

## What measures the design

Three facts, each verified, decide everything else:

1. **VRAM has no free tiles.** Across the prologue, a room and the Sylph battle: 248 of 256 tiles are non-zero and
   **zero** tiles are both unreferenced by the map and undrawn (`work/vwf/budget.py`). So the blitter can only use the
   32 tiles the engine already owns for text: `0xE0..0xEF` for line 1 and `0xF0..0xFF` for line 2.
   **A line is therefore 16 tiles = 128 px**, not the 144 px `docs/re/font.md` assumed (that count ran into the border
   column). 128 px is still 27 characters against today's 16.
2. **The wrap is a column count, not a pixel width.** `bank5:40A2` compares the column counter `0xC705` against
   `0x10` (and `0x11` for the full stop `0xA1`) and jumps to the line-advance at `0x4106`. Nothing in the engine asks
   how wide the glyph was, so a narrower font changes nothing on its own - the builder loop has to be replaced.
3. **The line the player sees is columns 2..17** (map rows 14 and 16), with `0x10E` borders at columns 0 and 19 and
   column 1 blank: text starts at x=16 and 16 tiles reach x=144.

## What replaces what

The builder loop at **`bank5:4086`** is the unit to replace, not the glyph copy:

```
4086  CD 3D 16   CALL 0x163D      ; next character -> A
4089  FE 07      CP 7
408B  30 15      JR NC,0x40A2     ; not a control code
40A2  FE A1 / FE A4               ; full stop is 2 columns, everything else 1
40B1  FA 05 C7   LD A,(0xC705)    ; column
40B4  B9         CP C             ; vs 16 (17)
40B5  D2 06 41   JP NC,0x4106     ; wrap
40B8  CD 54 41   CALL 0x4154      ; build the copy + map records for this character
```

Today each character costs one 16-byte copy into its own tile slot plus one map write. The blitter instead keeps a
bitmap of the line and re-emits only the tiles a new glyph touched.

## Layout

| What | Where | Size |
|---|---|---|
| glyph bitmaps, 1 bit per pixel, 8 rows, left-aligned to the pen | font bank (new ROM bank `0x80`) | 59 glyphs x 8 B = 472 B |
| advance per glyph, 1 byte | same bank, right after | 59 B |
| charset (glyph order) | build-time only (`work/vwf/charset.txt`) | - |
| line 1 bitmap: 16 bytes per row x 8 rows | WRAM (candidate `0xD300`, to be re-verified per scene) | 128 B |
| line 2 bitmap | +0x80 | 128 B |
| pen x per line, current tile, dirty flags | +0x100 | ~8 B |

The bitmap is 1 bit per pixel, **16 bytes per row** (128 px), ink = 1. It is expanded to 2bpp only when a tile is
uploaded, so the hot path (one glyph) touches at most two rows of two tiles.

## Blitting one glyph (the core)

Input: glyph pointer (bank `0x80`, 8 bytes), advance `w`, pen `x`.

```
for row in 0..7:
    g = glyph[row]
    byte = x >> 3            ; tile column within the line
    shift = x & 7
    a = g >> shift           ; bits that stay in this tile
    b = g << (8 - shift)     ; bits that spill into the next tile (0 when shift == 0)
    bitmap[row*16 + byte] |= a
    if shift: bitmap[row*16 + byte + 1] |= b
x += w
```

Two tiles are touched at most, so after the blit only those tiles need re-expanding. Cost per glyph: 8 iterations of
about 20 cycles = ~160 cycles, i.e. a whole 27-character line in ~4.3k cycles. Typing is one character every several
frames, so this is far inside the budget; the full line only has to be built when a page appears.

## Getting the pixels to VRAM

The display-list executor (`bank0:15F8`) already copies 16 bytes from any address to a VRAM tile and is what the engine
itself uses, so the blitter emits the same records rather than writing VRAM directly:

```
dest lo, dest hi, source lo, source hi     ; then 16 bytes are copied
```

Destination = `0x8000 + slot*16`; source = the WRAM scratch tile. Because the copy reads through `HL`, WRAM sources
work even though the executor switches to bank `0x2A` first. The map write is the same 3-byte record the engine
already emits (`dest lo, dest hi, tile index`).

That keeps the **only VRAM writer in the engine's own VBlank executor** - the blitter never touches VRAM while the LCD
is on, which is the rule that avoids the white-screen class of bug this project has hit before.

## Wrap, typing and pages

- The pen-based wrap replaces the column compare: before drawing a glyph, if `x + w > 128`, go to the line 2 buffer;
  if line 2 is also full, the page is done and the engine's own page machinery takes over. Word wrapping needs one
  glyph of lookahead (measure ahead to the next space, break before the word if it does not fit) - the same rule the
  corpus was re-flowed to.
- The per-character delay, the `▽` arrow and the page control bytes stay the engine's; the blitter only replaces what
  one character does to the screen.

## Staged plan, each stage with its test

| Stage | Deliverable | Test that must pass before the next |
|---|---|---|
| S1 | blit core + tile expansion + record emission, driven from a fixed string | the 16 tiles in VRAM equal `tools/make_font_vwf.py`'s `to_tiles(golden)` byte for byte |
| S2 | hook `bank5:4086`: characters from the real stream, own wrap | prologue pages 1-3 render; every page's tiles equal the golden render of its string |
| S3 | typing, page advance, the `▽`, control codes, tokens (`{04DB}` etc.) | the boss battle's three Sylph lines and a menu screen match the golden render |
| S4 | regression | `tools/check.py` 20/20; `tools/research/font_bank_test.py`'s prologue + boss scenarios still pass; a play-through of the prologue |

## Rules for the code

- The blitter lives in **bank 0** (a code cave; `tools/asm_compose.py` shows 225 free bytes at `0x3F1F`, and the far-call
  helper `0x04F7` reaches further if needed). It must restore the ROM bank it switched.
- The font table goes in a **new bank** (`0x80`, reached by growing the ROM to 4 MB - proven in
  `tools/research/font_bank_test.py`), because bank 0x2A's free run is 321 bytes and the table is 531.
- Never write VRAM outside the executor; never leave the wrong bank selected on return; keep every routine's entry and
  exit register contract in a comment (the engine's own conventions are undocumented, so the contract is ours).
- The golden renderer (`tools/make_font_vwf.py`, `render_line`/`to_tiles`) is the definition of correct output. If the
  ROM and the model disagree, the model is checked first and only then the ROM - never "fix" the model to match a bug.
