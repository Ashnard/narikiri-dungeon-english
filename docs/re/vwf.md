# The VWF renderer: design and current state

Goal: draw dialogue with per-glyph advances (m3x6 at 16 px, D25) instead of one fixed 8x8 tile per character, so a
line holds ~30 characters instead of 16 and fills the 128 px the box owns. **Installed in the build and the default**;
this file is the design the code is written against and the record of what broke on the way.

## What measures the design

Three verified facts decide everything else:

1. **VRAM has no free tiles.** Across the prologue, a room and the Sylph battle: 248 of 256 tiles are non-zero and
   **zero** tiles are both unreferenced by the map and undrawn (a WRAM/VRAM budget probe in the session log). So the
   blitter can only use the 32 tiles the engine already owns for text: `0xE0..0xEF` for line 1 and `0xF0..0xFF` for
   line 2. **A line is therefore 16 tiles = 128 px.**
2. **The wrap is a column count, not a pixel width.** `bank5:40A2` compares the column counter `0xC705` against
   `0x10` and jumps to the line-advance at `0x4106`; nothing asks how wide a glyph was. A narrower font changes nothing
   until the builder is taught to count *cells* instead of characters - which is what the density patch does.
3. **The line the player sees is columns 2..17** (map rows 14 and 16), text starting at x=16; 16 cells reach x=144.

## What replaces what

The engine draws a text page in two passes, and the renderer follows that split because VBlank has no headroom:

```
builder    bank5:4086  runs during the frame: fetch each character, compose it into a 128 px line bitmap, emit one
                       display-list record per character
executor   bank0:15F8  runs at the very end of VBlank: copies one 16-byte tile per record and writes one map cell
```

The original builder's `CALL 0x163D` at `0x4086` becomes `CALL 0x7AF5`; the executor's entry becomes a JP to a bank-0
stub that selects bank `0x80`.

The **compose** routine (bank 5, the builder's own bank - no bank switch is held across an interrupt):

- fetches the character itself (`CALL 0x163D`), maps the game's charmap to a glyph (below), blits the 8x8, 1-bit glyph
  into the line bitmap at the pen, and advances the pen by the glyph's advance;
- records `SLOTINFO[slot] = (line << 4) | column` so the executor can find the bitmap cell later, whatever the
  window's tile base is.

The **advance** routine replaces the engine's two per-character increments (`INC A / LD (0xC700),A` and
`LD HL,0xC705 / INC (HL)`), which are both NOPed:

```
if pen's cell > LASTCELL[line]:
    LASTCELL[line] = pen's cell
    slot++ ; column++
    if column < 16: PENDING = 1        # a cell may hold ink that no character record has copied yet
```

**Density is exactly this**: the slot (tile index) and the engine's column now advance once per 8-px cell instead of
once per character, so a line fills the 16 cells. The engine's own wrap check (`column >= 16`) still sees cells and
therefore still wraps at the right place; the overflow character is skipped by the composer and redrawn on the next
line.

The **executor** copies one tile per record, as the engine already did. For a **type-3 record** (a character) it looks
up `SLOTINFO[slot]`, expands that bitmap cell into the 2bpp tile buffer and copies it to the record's own destination.
For any other record type it copies the 16 bytes straight from the record's source, unchanged. It tests the record
*type* (`HL-1`), not the source address: the old source-range test only covered codes `0x20..0x5F`, so the full stop
(`0xA1`) and comma (`0xA4`) were copied out of the ROM as raw 8x8 Japanese tiles and the page's last cell kept them.

## Two things that make a line look finished

A glyph can spill into the *next* cell, and only the following character's record would copy that cell. So:

- **The page start is the reset point.** `0x4065` (the engine's page builder, called once per page) is hooked to clear
  both 128-byte line bitmaps, both pens, both `LASTCELL` and `PENDING`. A page always draws line 1 first, so this is
  enough for line 2 as well. Clearing on "column == 0" instead - the obvious first implementation - wiped the first
  cell's ink after every glyph in it, because with a variable-width pen the column stays 0 for the first two or three
  characters of a line.
- **The line end is flushed.** When the line ends (control 1 = line break, control 2 = page break) the flush checks
  `PENDING`; if the cell the pen last crossed into has ink, it writes one more record for it through the builder's own
  emitter at `0x40BB`, so the spill is mapped and copied. An *empty* crossed cell is skipped: its slot is reused by the
  next line's first character, and mapping it would show that character on the wrong line.
  The controls reach this through the engine's own 7-entry jump table at `0x4093` (entries 1 and 2 are repointed); the
  emitter's loop exit (`JP 0x4086` at `0x4103`) is hooked so that the flush's CALL returns to the flush instead of
  re-entering the builder - the control byte has already been consumed at dispatch time, so re-entering it would
  compose the first character of the *next* page into this one.

The blit also **clips the spill past x = 127**: cell 16 of row *r* is byte `(r+1)*16`, i.e. cell 0 of the next row of
the same bitmap, which would put the last glyph's tail at the left edge of its own line. The golden model clips, so
the ROM must too.

## The charmap is not ASCII

The composer maps a text byte to the glyph the project's charmap means by it:

| ROM byte | glyph drawn | why |
|---|---|---|
| `0xA1` | `.` (full stop) | the project's full stop (D7) |
| `0x2E` | `,` (comma) | the game's comma is `0x2E`; ASCII `0x2E` would be a full stop |
| `0x2D` | `=` | the game's `=` is `0x2D`; ASCII `0x2D` would be `-` (the table puts the `=` glyph in that slot) |
| anything else `0x20..0x7F` | itself | |
| any other high code | `.` | fallback |

## Where it lives

Layout in the 4 MB image (D27 - the release is a BPS patch, which can describe a larger file):

```
bank 0x80 0x4000  executor     the display-list replacement, one 16-byte copy per record
bank 5    0x7AF5  compose      the variable-width blit, the builder's own bank
bank 5    0x7C00  advances     indexed by character code - 0x20
bank 5    0x7C60  glyphs       indexed by (character code - 0x20) * 8
bank 5    0x7F60  advance      pen-driven cell advance
bank 5    0x7FA0  page start   clears both line bitmaps and pens
bank 5    0x7FC8  loop exit    returns to the flush under a CALL, else back into the builder
bank 0    0x3F9C  flush        finishes a cell the pen crossed into when the line/page ends there
```

Hooks: builder `0x14086`; executor `0x15F8`; page start `0x14065`; control table `0x14096`/`0x14098`; loop exit
`0x14103`; the two per-cell increments `0x140F3`/`0x140FF`; the punctuation overhang constant `0x140AB`
`0x11 -> 0x10` (with pixels a 17th cell would be outside the bitmap). `tools/vwf_patch.py` is the step; `build.py` runs
it after `expand_rom.py`.

WRAM (all of it verified untouched during the prologue, rooms and the battle by the session's `budget` probe):

```
0xD300..0xD37F  line 0 bitmap, 16 bytes/row x 8 rows, bit 7 = leftmost pixel
0xD380..0xD3FF  line 1 bitmap
0xD400/0xD401   pen per line (pixels)
0xD402..0xD411  the 2bpp tile being expanded
0xD412          glyph code (composer) / record type (executor)
0xD413          PENDING - a crossed cell with no record yet
0xD414          text line (0/1)
0xD415          column (cell index)
0xD416          pen & 7
0xD417          blit row counter
0xD41A          bitmap cell being expanded
0xD41B          FLUSHING - set while the flush drives the record emitter
0xD41C/0xD41D   destination of the current record
0xD41E/0xD41F   LASTCELL per line
0xD500..0xD5FF  SLOTINFO - (line << 4) | column per tile slot
```

## Verification

`tools/research/vwf_check.py` walks the prologue page by page and compares **what the map actually shows**, cell by cell
(blank cells must be blank), against the golden render of the characters the engine sent; `work/vwf/boss_vwf.py` does
the same for the Sylph battle through the executor's records (its box scrolls, so the screen row is not fixed). Both
apply the same code -> glyph mapping as the composer and both have to stay tile-exact:

```
prologue, pages 1-4 ............ MATCH (4 pages)
Sylph cutscene, pages 1-3 ...... MATCH
```

These run on `build/topnd_en.gbc` **and** on the ROM decoded from `dist/topnd_en.bps`, which is the file a player ends
up with. `check.py` also reconstructs the renderer step (`vwf_patch.apply`) and compares the whole image.

## What a line holds now

The prologue's first page - *A CHILD HOLDS   GREAT PROMISE.* - is one line, pen 126 of 128 px. A page longer than two
lines scrolls (the engine's own mechanism), and the box advances one engine page per two lines.

`tools/page_check.py` measures the corpus against this: 16 cells = 128 px, with the renderer's own advance table, and
reports pages whose **automatic** break falls inside a word. `tools/reflow_controls.py` fixes those (112 rows so far) by
replacing the space at the last word boundary with the engine's line-break control `{01}` - length-neutral, because one
space byte becomes one control byte. `check.py`'s word-split guard runs the same rule.

## What is left

- **Re-expand the text.** Most of the 4001 strings were written short because 16 characters forced it; they can now use
  ~30 a line. That is a wording pass over the corpus, not a renderer change. The old 16-glyph padding is still in the
  text (it shows as double spaces mid-line), so the pass should also collapse it. **In progress**: the mechanical
  re-flow and the creative batches (`tools/vwf_batch.py` -> `tools/merge_vwf_batch.py`) are the loop; the rows with the
  most free slot bytes go first.
- **The lost controls.** 2200 of 4001 strings lost the `0x01`/`0x02` controls their Japanese held
  (`tools/research/control_loss.py`). Only the rows whose new wrap needed a break have them back; restoring the rest is
  the page-pacing pass.
- **Page pacing is an open ruling (D29).** A page now holds two 128 px lines (~60 characters), while the Japanese pages
  were sized for two 12-glyph lines - so keeping the Japanese page count leaves most pages about one line full, and 160
  rows that lost their page breaks (`tools/repaginate.py --dry-run`) would page more often than the Japanese. Merging
  (or restoring) pages is a decision for the owner, not the renderer; until then the creative merge keeps the Japanese
  count and the audit tool only reports.
- **Narrow windows.** The battle's item-description panel draws through the same builder but is ~7 cells wide; the
  128 px rule overflows under the item list (pre-existing, `docs/status.md` beta18 state 1). It needs a per-window
  width, which the engine does not have.
- **The costume encyclopedia's 32-cell field** is a separate printer, not this renderer: 52 of the 94 descriptions are
  still truncated there (beta17).

## Bugs found and fixed on the way (worth knowing)

- **A message with a name-insert token lost its whole page.** "GOT {04A6}." (the blue-gel chest, drawn as "GOT BLUE GEL.")
  opened an *empty* box: the page's text was composed but no record ever reached the VRAM map. The dispatch hook at
  0x7FC8 used `FLUSHING` alone to tell the flush's own emitter return from the builder's normal loop exit - but a
  message with a `0x04` insert re-enters the builder from the control handler *while the flush is pending*, and that
  nested exit cleared the flag and `RET`ed out of the builder, so the page never reached its flush. The hook now also
  checks the return address on the stack (the flush's `CALL` leaves 0x3Fxx; a nested entry leaves the handler's address)
  and only the 0x3Fxx case is the flush. Found with the player's mGBA savestate (`tools/gbdbg/extract_state.py` +
  `mgbarun`), which also showed the previous release rendering the same state correctly - the regression was in the
  density patch, not in the text.
- **`gbdis.py` mislabels `0x1C`** as `DEC E`; it is `INC E`. Check the raw bytes for anything that matters.
- The assembler emitted `jr` as **one byte** and then wrote the offset over the opcode; it now emits the pair and
  asserts the opcode is still there.
- The line bitmap was never cleared between lines (then: the `column == 0` reset); it is now reset at the page start.
- Code that lives in a switched bank cannot select another bank and keep running; that is why the compose lives in
  bank 5 and the bank-0 flush touches WRAM only.
- The per-cell advance read `LASTCELL[line]` as `BC = (cell << 8) | 0x1E`, i.e. from ROM, not from `0xD41E`; it never
  advanced. Fixed with a proper `LD DE,0xD41E / ADD HL,DE`.
- The executor's source-range test missed `0xA1`/`0xA4` (above).
- A crossed-but-empty cell was mapped to the next line's tile (the flush's ink test).
- The last glyph was clipped at a line end with no following character (the flush itself).
