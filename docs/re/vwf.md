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

## Where this stands

The renderer is **installed in the build** (`tools/vwf_patch.py`, run by `build.py` after the text steps) and verified
tile-for-tile on the shipped `build/topnd_en.gbc`: prologue both lines MATCH, all three Sylph cutscene pages MATCH,
and `check.py` is 20/20 including its reconstruction guard, which now applies the same step.

Layout in the 4 MB image (D27 - the release is a BPS patch, which can describe a larger file):

```
bank 0x80 0x4000  executor   the VBlank display-list replacement, one 16-byte copy per record
bank 5    0x7AF5  compose    the variable-width blit - the builder's own bank, so no switch is held across an interrupt
bank 5    0x7C00  advances   indexed by character code - 0x20
bank 5    0x7C60  glyphs     indexed by (character code - 0x20) * 8
bank 5    0x7F60  advance    when the pen crosses an 8-px cell (only used when density is on)
```

`tools/expand_rom.py` grows the image and sets the header size code; `tools/vwf_patch.py` installs the renderer.

- Composition runs in the builder (`bank5:4086`, frame time) and the executor copies the tile for the slot it holds -
  one 16-byte copy, the engine's own VBlank cost.
- `tools/research/vwf_check.py` and `work/vwf/boss_vwf.py` compare every referenced tile against the golden render of
  the characters the engine actually sent, on the built ROM.
- The font is **m3x6 at 16 px** (D25). Its advance is 4.15 px, so the 16 cells hold ~30 characters.

Known, still open:

- **Density.** The builder advances its tile slot and column once per *character* (`0x40F3`, `0x4102`), so a line
  still breaks after 16 characters and fills only about half the box. Driving both increments from the pen instead
  (`--density`) gives **32 characters on one line in 15 cells** and wraps at the right place - it works geometrically,
  but the per-cell tile mapping then mis-verifies against the golden model, so the flag stays off until that is
  understood. Fixing it is the difference between "more legible text" and "more text".
- **The font is m3x6 at 16 px** (D25, superseding D24's first choice). Pixuf 8 px draws **"CREAT PROMISE."** in game
  because its `G` differs from a `C` by one pixel; m3x6 draws **"GREAT PROMISE."** and needs one fewer tile for the same
  line (`docs/screenshots/49_g_pixuf_vs_m3x6.png`). Both builds pass the tile-exact check, so this is a font property,
  not a renderer defect. m3x6's advance is 4.15 px, about 30 characters a line.

## Layout

The blitter exists and is proven at the pixel level, in a **test ROM** (`work/vwf/vwf_test.gbc`, built by
`tools/research/vwf_build.py`; nothing here is in `build/` or `script/` yet):

- `tools/asm_blitter.py` assembles a 306-byte replacement for the display-list executor, plus a 31-byte bank-0 stub.
  The executor's hook is `0x15F8 = JP 0x3F1F`; the stub selects bank `0x80` and jumps in; the copy and the bank-1
  restore run from a second bank-0 stub, because switching ROM banks from bank `0x80` would unmap the running code.
- It consumes the engine's own records unchanged: the engine still builds one record per character and still writes
  one map cell per character, and the blitter composes those characters into a line bitmap with the real advances.
- **Verified**: for the prologue's first line the WRAM bitmap at `0xD300` matches
  `tools/make_font_vwf.py`'s golden composition on **1024 of 1024 pixels** (`work/vwf/bitmap_cmp.py`), and the
  executor still processes all 30 records the baseline does (no regression in the flow).

What is *not* right yet is **when tiles are copied**. The engine copies the tile of slot *c* while drawing character
*c*, but with a ~4.6 px advance a tile only becomes final about two characters later, so the copied tile is still
half-composed. Two ways out, and the second is the one to take:

1. copy lazily (tile *k* when the pen passes `8(k+1)`) and finish the line's trailing tiles afterwards. Works, but
   either lags a line behind or bursts ~7 tile copies in one call - both visible.
2. **pack the glyphs into tiles and copy a tile when it is full.** A tile holds one or two glyphs depending on their
   widths, so a line still holds ~30 characters, each tile is copied once and only when complete (one copy per ~2
   characters - *cheaper* than the engine today), and the only extra work is rewriting the line's 16 map cells at the
   end of the line, because two characters then share one tile index.

Option 2 fits the engine's own VBlank budget and removes the timing problem entirely, so S2 is "tile-packed pairs
plus the line-end map rewrite", not "lazy copies".

### The window is the real constraint (round 2)

The copy schedule is now implemented - tiles are copied when the pen has passed them, the tile the pen is inside is
copied on the line's last character, and one right-hand tile is blanked per call - and the composition is still
**1024/1024 pixels exact**. But the dialogue's map cells still come out full of holes, and the reason is not the
schedule at all:

| build | what it does | map cells |
|---|---|---|
| baseline | - | complete (`E0..EF`) |
| **null** | parse the record and return at once | **complete** |
| compose-only | blits into the bitmap, no VRAM traffic | **holes** |
| full | blits and copies | holes |

So ~250 cycles of *WRAM* work inside the executor is enough to break the engine's map write. The engine runs its
executor at the very end of VBlank: its own 16-byte copy plus the 3-byte map write is all that fits, and anything
extra pushes the map write into mode 3, where the PPU drops it. One executor call happens every **3 frames**, so this
is not a shared-frame budget - it is that the map write has no headroom left.

**Consequence: the composition must move out of the VBlank window.** The engine already splits the job in two:

- `bank5:4086` - the *builder*, runs during the frame, fetches each character and emits display-list records;
- `bank0:15F8` - the *executor*, runs at VBlank and only copies.

So the blit belongs on the builder (WRAM work, frame time, free) and the executor keeps exactly the work it had - one
16-byte copy - pulling the *pre-composed* tile instead of the glyph:

```
builder hook:  bank5:4086 `CALL 0x163D` becomes `CALL compose_stub`
compose_stub:  call 0x163D (fetch the character, as before)
               select bank 0x80, call the compose routine (bitmap + pen, WRAM only), restore bank 5, return
executor hook: unchanged from now, except it copies the composed tile and never blits
```

That keeps the VBlank cost identical to the engine's own and leaves the variable-width maths in dead time. It also
means the compose routine must be reachable from a bank-5 caller: the stub lives in bank 0 (always mapped) and does
the bank switch, exactly like the executor's entry stub already does.

### Bugs found and fixed on the way (worth knowing)

- **`gbdis.py` mislabels `0x1C`** as `DEC E`; it is `INC E`. Reading the executor through it gives a copy loop that
  looks like it runs backwards. Check the raw bytes for anything that matters.
- My assembler emitted `jr` as **one byte** and then wrote the offset over the opcode, so every jump was garbage. It
  now emits the pair, resolves against the byte after it, and asserts the opcode is still there.
- The line bitmap was never cleared between lines, so every page ORed onto the last one's ink. Fresh lines clear it.
- Code that lives in a switched bank cannot select another bank and keep running; the copy and the register pops have
  to happen from the fixed bank.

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
