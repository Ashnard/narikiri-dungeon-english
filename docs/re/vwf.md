# The VWF blitter: design

The font is `LIGHT` in `script/font_drawings.py` since D61. Older sections name Pixuf, the font up to RC4.

Goal: draw dialogue with per-glyph advances (Pixuf first, m3x6 as the alternative - D24) instead of one 8x8 tile per
character, so a line holds ~27 characters instead of 16. The branch now builds a separate 4 MB VWF translation ROM
from the hash-pinned Japanese ROM and the current English translation sources.

## Post-prologue renderer and border recheck (2026-11-17)

The report that dialogue reverted to the stock font after the prologue was not reproducible on the current production
ROM. PyBoy replayed four saved-story checkpoints (33 pages): all 507 observed text glyphs used VWF, including later
camera-scrolled dialogue, and none used the native glyph path. The 26 pages whose text is fully visible to the glyph
hook matched golden tile bytes; three pages with runtime name insertion were excluded from that byte comparison because
the inserted name glyphs bypass the source-stream trace, and remain covered by the dedicated name-token verifier.

The saved-page verifier now reads hard line-break controls from the ROM between glyph callbacks, so a line like
`KEEP DATA.` / `SAVE AT STONE.` is compared as two rendered lines. It ignores the one animated arrow cell when comparing
frame edges and groups comparisons by source bank, avoiding false failures when a checkpoint transitions to another
scene. Across the 33-page walk, textbox borders and shared tile `F0` remained stable within each scene/layout group.
`tools/check.py` and all six general PyBoy routes also pass on the rebuilt ROM. The 63 native fallbacks remain limited
to unresolved control, symbol, and fixed-layout cases; do not treat the fallback count as untranslated dialogue.

The wording at `0x00E6FA` was tightened from `COME PLAY, BIRD!` to `PLAY, LONE BIRD!` for the Japanese orphan-sparrow
haiku. The original 17-byte slot remains intact, and the word-boundary guard passes.

## Implementation progress (2026-11-16)

Work is on branch `vwf-japanese-baseline`. As of D46, the main build is the 4 MiB VWF build: `tools/build.py`
rebuilds the 2 MiB classic base `build/topnd_en.gbc` from the pinned Japanese dump (`rom.sha1`, SHA-1
`ef322f4160ceebd8da67758ebd73225190af6d23`) via `tools/build_classic.py`, then applies the VWF renderer to emit
the main 4 MiB `build/topnd_en_vwf.gbc`. `tools/build_vwf.py` remains a compatibility alias for `tools/build.py`;
the 2 MiB classic base is still available for structural checks and historical Beta snapshots. The output report
records the Japanese-source hash, base hash, text eligibility counts, and VWF ROM hash.

The Pixuf generator produces the 60-glyph table (`font.bin`, 480 bytes; `widths.bin`, 60 bytes) and a golden renderer. Code `0x27` maps to a dedicated pixel heart for the localized English pages that retain the game heart symbol.
`tools/vwf_core.py` models the one-bit line blit, expands it to 16 2bpp tiles, and encodes the live 8-byte queue
records; its selftest matches three strings against Pillow. `tools/vwf_rom_harness.py` starts from the hash-pinned
Japanese ROM, grows it to 4 MB, and hooks the live bank-5 glyph builder at `0x40BB`. Each decoded glyph is blitted from
the game stream into one of two 128x8 WRAM bitmaps; a fixed-bank helper reads ahead from `C706:C707` and measures the
current word to wrap before it when possible. The existing `0x02` page control flushes the bitmap to the engine's
VBlank queue. Bank `0x80` code disables interrupts while active to keep the mapper stable, then reenables them before
returning. The camera-scrolled name and cutscene pages at `0x0A1D7C`, `0x0A1D7D`, `0x0A1D92`, and `0x0A1D93` now
render with VWF. The display-copy wrapper preserves the current WRAM bank across VBlank transfers; this fixed page clears
that previously left old glyph pixels in the bitmap. The separately reproduced cold-route page at source `0x0A1B85`
still needs explicit coverage. Other scrolled dialogue layouts also need coverage before release.

The harness assembles and emits a 4 MB `work/vwf/rom_vwf_live.gbc` from the hash-pinned 2 MB Japanese ROM. At the
real prologue source anchor (`0x0A1B0B`), it substitutes a compact reflow of the existing five fixed-width English
pages with three expanded pages. PyBoy verified all three pages against the golden tiles, with exact page hashes
`9b18901a610b8eccd57b88e0a60e86dbd847c604`,
`6aabfb0c7ab066980bd7f14b79a8155a52179e9a`, and `5dc2017371eea7516ecc4a0ff7008e3e784bb87a`. The first page
reflows 57 characters across two lines; the queue maps columns 2..17, and every captured border map cell remains
unchanged. To preserve the shared frame tile `F0`, VWF now maps the second line to `F1..FF` and limits that line to
120 px; line one still uses `E0..EF` at 128 px. The fixture matches the golden bytes in all 31 uploaded tiles and
confirms the original `F0` VRAM bytes and frame map cells are unchanged.

The full-build route exposed integration defects beyond the fixture: the text-copy executor's source bank had been
changed globally to bank `0x80`, blanking normal ROM-backed dialogue; a duplicate assembler label sent ordinary glyph
dispatch into a stray `RET`, corrupting the caller's stack; native page controls skipped the game's original
`0x02` -> `0x01` transition; and the native 11-column counter stopped VWF text mid-word. Those code paths now preserve
the executor bank and register/stack contract, route native page controls through `0x4132`, and keep the native column
counter clear for VWF pages. The display-queue terminator was also corrected to `0x01`, which enters the engine's
state-8 input wait; `0x02` is a map-write record in the display-queue format. The isolated PyBoy fixture still matches
golden VRAM tiles and border cells after this change.

The current full-corpus build compacts and marks 9,370 pages for VWF; 63 pages with unresolved controls, symbols or
fixed layouts stay on the stock renderer. There are no source-slot overflows. Wide supported-glyph pages can be split at word boundaries by replacing
their separating space with an extra `0x02`, so this does not consume more text bytes; the current corpus needed zero
automatic breaks. The build comparison finds 130 rows whose final bytes differ from the direct translation row: 70
fixed-layout costume descriptions padded or repointed by `form_descriptions.py`, 59 intentional SKL aliases, and one
status-personality overlap. Each SKL record begins with a type prefix (`1 ` or `2 `); `script/manual.txt` writes its
English body at `+2`, which is the address the SKL screen reads. Those records are correctly translated and intentionally
remain native due their fixed layout. `prepare_full_translation()` now reports them as `native_overlaid=59`. The status
row at `0x14A3B` overlaps an interior text pointer at `0x14A40`; the manual translation now uses `MANY A GENIUS IS ODD.`
with the complete 16-column-safe suffix `A GENIUS IS ODD.`, so both addresses read complete sentences and
`base_differences=0`.

### Native fallback audit (2026-11-17)

The current production build marks 9,370 pages for VWF and leaves 63 native fallbacks; these are not primarily missing Latin glyphs. Run
`python tools/research/audit_vwf_fallbacks.py` to reproduce the builder's classification and write every fallback page
with its reason to `work/vwf/native_fallback_audit.json`. The current reason breakdown is generated in that report; remaining fallbacks include unresolved dynamic controls, symbols, and fixed-layout cases. The prompt at `0x09C5A4` now reads `1: BY NAME.|2: LIKE FAMILY.|`, avoiding an uninitialized `{04D8}` inside the choice text and adding the first option to VWF. A forced pre-choice `{04D8}` probe is not representative of the selected value; the live post-choice route now exercises the maximum eight-character stress name through `0x09C631`. Its dynamic glyphs render through VWF with the frame and shared `F0` intact. `{04C0}` pages are eligible when their nested values and suffixes are understood by the classifier. The camera-scrolled name-intro pages are VWF-enabled and covered by the runtime name-token route. The 107 `{05C0xx}` bank-9 labels now enter VWF with
exact measured widths; supported labels
are validated against the game text encoding and available glyphs during the build. PyBoy fixtures cover the short `CLS`, spaced `PINK GEL`, and
long `WINGBOOT` forms. Their inserted labels, suffixes, and two following pages match golden tiles while preserving maps,
textbox borders, and tile `F0`. The five context-selected `{05E8xx}` controls (`E803`, `E806`, `E809`, `E83A`, `E8FD`)
now share a conservative width reservation equal to the widest translated bank-9 label. Their live handler already
preserves VWF through the inserted string; only the source-page classifier and width planner needed extending. PyBoy
fixtures cover selector 5 (`FIGHTR`), selector 89 (`RED GEL`), and the widest table label, selector 141 (`STR EARRING D`);
all three pages and two successors match golden tiles, preserve textbox borders and tile `F0`, and complete without a
crash. Use `python tools/research/verify_vwf_wrapped_pages.py --prefix 05E8FD --context-selector 141` to repeat the
widest-label case. A forced `{04C0}` probe from a cold-route state expands to chained ROM dialogue rather than a
simple fixed label, so each use needs its resolved insertion and suffix semantics understood. The live village page at
`0x09C307` now preserves `{04C0}{05C6CA}`, renders the seven-glyph value `NARIHSE`, and matches golden output through the
VWF route. A separate bank-9 pointer table exists at `0x25C9D`, but forced `{05C8xx}` controls did not emit those labels through the
text dispatcher; this family remains native until a correctly contextualized runtime route proves the expansion path. The
earlier `{05E8FD}` probe used an unrelated prologue WRAM context and its raw-byte result was not representative; the
contextual selectors above are the valid runtime fixtures. The raw heart symbol on the two affected rows is now eligible
for VWF with a custom 8x8 bitmap. The PyBoy `--heart` fixture verifies its golden tile bytes and advances through two further pages with unchanged borders and tile `F0`. The observed `{06E8xx}` and `{06E4xx}` numeric forms are now supported through the game's signed decimal
formatter, and the build reserves 11 glyph advances for each value. A PyBoy fixture forced `{06E806}` to
`8388607`; the number and surrounding dialogue matched the golden renderer, preserving borders and tile `F0`.

The classifier previously rejected any page with more than one context-selected `{05E8xx}` insertion. That limit is
removed: the live insertion handler and marker table process each token independently, and each value reserves the
widest known label width. This moves the two dialogue pages at `0x074E32` and `0x075139` into VWF. The paired PyBoy
fixture inserted `FIGHTR` and `RED GEL` on one page; all three pages matched golden tiles, map rows, textbox borders,
and shared tile `F0`, with no crash. The full check suite, saved story walk, and scripted routes pass on the resulting
build. Other fallback control families remain native pending contextual traces.

### Fixed house-name insertion and cold route (2026-11-16)

The first playable house page at `0x09C013` fell back to the stock font because its `{05A1}` insertion was not known to
the VWF classifier. Its stream is `{04C0}{05A1}{02}`; the final byte is consumed by the control and the live expansion
is `MY HOME.`. The build now measures the fixed insertion from the translated `0x00E653` string plus its observed final
period, records the marker at the two-byte control, and wraps it as dynamic text. On a cold PyBoy route after name entry,
the page draws `THIS IS MY HOME.` with all 16 glyph callbacks VWF-active; the next `DIO AND MELA LIVE HERE` page and the
following location/year/peace pages also stay active. The visible frame remains intact. The first-page wording was
changed to remove the duplicate article, and the nearby introduction now reads `ON AN ISLE SOUTH OF FREILAND.` and
`YEAR: 4408.`. The name prompt and two baby-introduction lines were also polished while preserving the stock-font
16-column break guard. Current build hash: `28d48823db729a0a603e1d3852cde45e3bb851f8`; 9,346 pages marked, 81 native
fallbacks, zero slot overflows. `verify_vwf_live_name_page.py` still matches golden tiles at SCX 96 and preserves the
border map, attributes, and `F0` tile; the supplied costume menu save route completes on this build.

The shared item-name table now relocates all six grades of four equipment families as full names (`STR EARRING`,
`DEF RING`, `WIS BROOCH`, `SPD SCARF`). Their shortened source slots are intentionally left out of the translation
corpus because the live item pointers resolve to the relocated English entries. The cold PyBoy name route now continues
through the second child-name prompt and four following story pages; all captured glyphs are VWF-active and the frame
remains intact. The exact rendered pages and full-name pointer read-back are recorded in `docs/status.md`.

The `{05DAxx}` fallbacks also cannot be treated as ordinary zero-width controls. In a temporary PyBoy ROM, forcing
`{05DA2B}` at the start of a VWF page left that page without VWF callbacks and failed the golden tile comparison,
although the frame map and shared tile `F0` stayed intact. A second fixture with `{05DA01}` visibly inserted `SWORD`
above the following dialogue. Disassembly shows the stock `{05}` dispatcher routes subcode `0xDA` through bank-0
code at `0x023E`, which writes the operand to timer register `0xFF07`; that write is only part of the observed path.
Do not mark these operands as zero-width: the context-derived label and its line/width behavior are still unresolved.
Keep the `{05DAxx}` pages native until a live dialogue trace captures the label source and following glyph/page state.

The two remaining `{04E8}` fallbacks are also runtime substitutions. Static disassembly of bank-0 handlers `0x12F6` and
`0x13CD` shows the handler deriving a selector from a three-byte WRAM record, then calling bank-2 `0x5A6A` to look up
a ROM string pointer before `0x1549` swaps the text source. The visible `S` after `{04E8}` is therefore not enough to
predict the inserted string or its width. A forced `{04E8}` fixture from the generic prologue dispatch did not produce
the expected VWF tile bytes, although the frame and shared `F0` remained intact. Keep the two bank-2 rows at `0x00B538`
and `0x00B563` native until a real dialogue trace captures the WRAM record, selected bank-2 pointer, insertion length,
and suffix continuation. The three costume-change notices at `0x0ABB59`, `0x0ABB6C`, and `0x0ABB7F` now use concise
English that avoids the unresolved subject insertion; the first two retain the supported `{05E806}` destination label.

Explicit `{01}` line breaks are accepted on VWF pages that fit in the two-line box; this moved 12 pages from native to
VWF. The renderer resets the stock line/column counters at VWF page transitions so a hard break cannot shift the
following page.

### Camera-scroll-aware text map (2026-11-16)

The later village scene at `0x09C307` scrolls the background by 96 pixels while the dialogue text remains screen-relative.
The live flush routine places map records at columns `SCX / 8 + 2` instead of fixed column 2 and retains the row-14 map
base when applying the scroll. `tools/research/verify_vwf_live_name_page.py` checks the real saved route: all 31 tiles
match the golden renderer, map changes stay inside the intended text cells, CGB map attributes and shared tile `F0`
remain unchanged, and the page reaches its input wait. Four following story pages also record VWF glyphs through the dynamic names and into the next scene, including the scroll change from 96 to 16 pixels. `live_glyph_routine` initializes pen X from `SCX & 7`, and golden composition uses the same phase. The verifier passes at actual SCX 96 and synthetic phase 97 forced at glyph/flush hooks; this checks phase-aware tile generation, not a naturally occurring fractional camera position.

The production path now preserves `{03xx}` parameter controls through the stock handler and continues with VWF at the
next glyph. The 3-page PyBoy fixture starts with `{03D9}`, exercises that real control handler, wraps the first line, and
advances through both page boundaries. All 31 uploaded tiles on all three pages match the golden renderer exactly;
the border map and shared tile `F0` remain unchanged. A state-loaded run initially exposed stale line-buffer pixels on
this path. The marker routine now clears both 128-byte line buffers when it activates a new VWF page, before passing
through the control. Test details: `work/vwf/vwf_wrapped_pages_03d9_test.json`. Other parameter values in the `{03xx}`
family and the 148 remaining native pages still need coverage.

Each tile upload is an eight-byte queue record beginning with command `0x03`, then the four-byte copy header and
three-byte map write. The queue ends with `0x01` to enter the game's state-8 input wait. PyBoy verifies the queue
against the live Japanese-ROM executor, the resulting tile bytes against the golden renderer, and the textbox borders.
The supplied costume-menu route retains its frame borders.
The cold PyBoy route originally reached "THERE WAS MORE," then blanked on the next page and stalled during marker
lookup. Checkpoint tracing showed the page marker was present. The far-call trampoline executes `EI` before entering
bank `0x80`; marker lookup then temporarily changes the MBC bank to read the page bitmap. An interrupt during that
window could resume the bank-`0x80` routine against another bank and corrupt the stream/stack. The marker routine now
executes `DI` on entry and `EI` immediately before every return. The cold route now reaches the name keyboard, accepts
`MELA`, and renders `THE GIRL IS MELA.` afterward with all dialogue pages nonempty. PyBoy screenshots at the dialogue
boundaries and after name submission show the textbox borders intact. The fixture still matches all 31 uploaded tiles,
the frame map, and shared tile `F0`.
### Dynamic-wrap and multi-page regression (2026-11-16)

`tools/research/verify_vwf_wrapped_pages.py` exercises the production hook from a saved control-dispatch state with a disposable three-page stream. The `{03D9}` and `{04D9}` variants wrap the first page at a word boundary and advance through two page transitions. Every upload matches the golden renderer across the 31 VWF tiles; both tile-map rows match, the border map and shared tile `F0` remain unchanged, and PyBoy reports no crash. Run `--prefix 04D9 --explicit-break` for a hard line break and `--prefix 06E806 --numeric-max` for the largest positive signed 24-bit value. The `{05C0xx}` label fixtures (`CLS`, `PINK GEL`, `WINGBOOT`) cover inserted text, suffix continuation and two further pages.

The four formerly truncated `{06E8}` completion notices are now supported, leaving 59 unsafe native fallbacks. Disassembly proves the complete token is `06 E8 00`: opcode 06 dispatches through bank-5 414E to bank-0 1386/13CD, and zero selects the signed 24-bit record at CAE3. It is not a terminator or a state-control token. The builder preserves both fragment addresses and marks the full logical message together. `--prefix 06E800` verifies 12345 plus following text; `--prefix 03D9 --completion-notice` replays actual built completion bytes and production markers with costume selector 5. Both fixtures match all golden tiles and preserve borders through three pages. This verifies the renderer in controlled context; natural completion-event coverage remains outstanding.

The generic `--translation-address 0x08051D` and `--translation-address 0x08058F` runs exercise the revised bush-baby quest text through the same saved dispatch state. They verify every page against golden tiles, map rows, border cells, and tile `F0`; the ROM translations also pass the stock 16-column no-midword-wrap guard. Use this option for another translated row when a focused renderer regression is useful.

The 4 MB build is not release-ready: review untranslated dialogue, expand supported dynamic controls, and broaden runtime coverage beyond the prologue. The camera-scrolled name-intro route now renders VWF; see the production runtime tests above.

### Player-entered names

The full VWF build applies the 59 name-entry edits from `script/menu.py`, and build-time validation checks every input
code has a glyph. Runtime QA enters `MELA`, accepts default `DIO`, and exercises the `{04DB}`, `{04DA}`, and `{04D9}`
expansion paths. A forced `{04D9} ASKED OF FRANCINE.` fixture confirms the dynamic name glyph and static suffix render
through VWF, with both tile rows matching golden bytes and the border map preserved. Marker eligibility is cached only within one dialogue page and reset at boundaries, preventing stale VWF state from
leaking across name entry while preserving the active bitmap between glyphs. Carry into a ROM suffix only continues
after a dynamic name glyph was actually drawn. The camera-scrolled prologue pages now render through VWF; PyBoy advances through the name pages and four following camera pages without a crash. The supplied costume-save route also completes the list, info, and return screens with the frame intact. Broader story routes and general camera-scrolled layout support remain open before release.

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
| line 1 bitmap: 16 bytes per row x 8 rows | WRAM `0xDA00` | 128 B |
| line 2 bitmap | `0xDA80` | 128 B |
| both lines as 32 2bpp tiles | `0xDB00`-`0xDCFF` | 512 B |
| pen, line, page flags | `0xDDE0`-`0xDDFF`, cleared at boot | 32 B |

### Renderer RAM

In colour mode these addresses are in WRAM bank 2. **The original Game Boy has no WRAM banks**, so there the same
addresses are the game's own RAM. Up to RC3 the buffers sat at `D0F0`, `D2F7`-`D5FF`: on a DMG the game's lists showed up
as dots over the text, and the renderer overwrote game variables around `D484`. So keep renderer data inside
`DA00`-`DE7F` (free part: `DD00`-`DDDF`, `DE00`-`DE7F`). The boot code fills RAM with `AA`; `D957`-`DE7F` still held it
in all 2,395 savestates in `work/`, and the only code found using any of it is bank `0B` (`D957`-`D95D`) and bank `0D`
(`D981`-`D9F0`). The fill's `AA` would read as set flags, so `ram_init_routine` (bank 1 `7A50`) clears the variables after it.

Each line bitmap is 1 bit per pixel, **16 bytes per row** (128 px), ink = 1. Line two uses only its first 15 tiles
(120 px) so tile `F0` remains owned by the game. The bitmap is expanded to 2bpp only when a tile is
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
itself uses, so the blitter emits the same records rather than writing VRAM directly. A live queue captured from the
Japanese ROM confirms an **8-byte stride**: the `0x03` command at offset 0, a four-byte copy header, then a three-byte
map write. The dispatcher skips the command before calling the copy helper; after both writes, the next action begins
eight bytes later.

```
dest lo, dest hi, source lo, source hi     ; then 16 bytes are copied
```

Destination = `0x8000 + slot*16`; source = the WRAM scratch tile. Because the copy reads through `HL`, WRAM sources
work even though the executor switches to bank `0x2A` first. The map write is the same 3-byte record the engine
already emits (`dest lo, dest hi, tile index`). `tools/vwf_core.py` encodes complete 8-byte records for both lines:
slots `0xE0..0xEF` map to row 14, and `0xF1..0xFF` map to row 16. Slot `0xF0` is never written or mapped by VWF.

That keeps the **only VRAM writer in the engine's own VBlank executor** - the blitter never touches VRAM while the LCD
is on, which is the rule that avoids the white-screen class of bug this project has hit before.

## Wrap, typing and pages

- The pen-based wrap replaces the column compare: before drawing a glyph, if `x + w > 128` on line 1 or `x + w > 120`
  on line 2, go to line 2 or finish the page. Word wrapping needs one
  glyph of lookahead (measure ahead to the next space, break before the word if it does not fit) - the same rule the
  corpus was re-flowed to.
- The per-character delay, the `â–½` arrow and the page control bytes stay the engine's; the blitter only replaces what
  one character does to the screen.

## Staged plan, each stage with its test

| Stage | Deliverable | Test that must pass before the next |
|---|---|---|
| S1 | blit core + tile expansion + record emission, driven from a fixed string | **passed**: all 31 uploaded tiles match the golden output, `F0` tile bytes and border map stay unchanged; the fixture wraps to line 2 |
| S2 | hook `bank5:4086`: characters from the real stream, own wrap | **passed at the prologue anchor**: five fixed-width pages reflow to three VWF pages; all page tiles match golden output and textbox borders stay intact |
| S3 | typing, page advance, arrow, controls and name tokens | **passed on the prologue and name-entry route**: `{03D9}` and `{04D9}` fixtures wrap across three pages with golden tiles; entered names and the four following camera-scrolled pages render in VWF. The final camera-scene page matches the golden bitmap and tile bytes exactly. |
| S4 | regression | **partial**: cold-boot `tools/check.py`, `verify_vwf_name_tokens.py`, `verify_vwf_wrapped_pages.py`, and `verify_vwf_rom.py` pass. PyBoy costume-save route also completes list to info to list with `KILU` and intact borders. Full story/battle coverage and other camera layouts remain open. |

## Rules for the code

- The blitter lives in **bank 0** (a code cave; `tools/asm_compose.py` shows 225 free bytes at `0x3F1F`, and the far-call
  helper `0x04F7` reaches further if needed). It must restore the ROM bank it switched.
- The font table goes in a **new bank** (`0x80`, reached by growing the ROM to 4 MB - proven in
  `tools/research/font_bank_test.py`), because bank 0x2A's free run is 321 bytes and the table is 531.
- Never write VRAM outside the executor; never leave the wrong bank selected on return; keep every routine's entry and
  exit register contract in a comment (the engine's own conventions are undocumented, so the contract is ours).
- **Mask interrupts around every far call to bank `0x80`.** The far-call trampoline and its return stub temporarily
  map the target bank. Letting VBlank interrupt that interval can corrupt the text renderer's return path. Banked VWF,
  marker, and flush routines return with interrupts masked; their caller executes `EI` only after the trampoline has
  restored the previous ROM bank. The regression was reproducible as a cold-boot stall on the third prologue page.
- **Restore the game's WRAM bank (1) before `EI`, never after it.** The renderer's state lives in switchable WRAM bank 2
  (`SVBK`), while the VBlank sound driver keeps its state in bank 1 (`D000-DFFF`). In RC6 each dispatch entry selected
  bank 2 with interrupts on and then ran `EI` (after a far call or at the hook exit) before restoring bank 1; the page
  flush also held `DI` for about half a frame, so its pending VBlank nearly always entered the sound driver with bank 2
  mapped. The driver read zeros/garbage for its state, wrote `NR51=0`, and the music paused for 1-8 frames at every
  dialogue page. Every hook now does `DI` before selecting bank 2, keeps interrupts masked through the work, restores
  bank 1 while still masked, and only then executes `EI`. `tools/check.py` (`t_vwf_wram_bank_order`) rejects a dispatch
  that runs `EI` with SVBK=2; `tools/research/audio_gap_probe.py` plays the prologue with sound emulation and rejects
  silent frames after the first box (fixed build: 0 silent frames; `build/topnd_en_rc6.gbc`: 25 across six runs).
- The golden renderer (`tools/make_font_vwf.py`, `render_line`/`to_tiles`) is the definition of correct output. If the
  ROM and the model disagree, the model is checked first and only then the ROM - never "fix" the model to match a bug.


The VBlank display-copy wrapper must preserve the caller's current WRAM bank. The renderer's scratch state and bitmap live in bank 2; restoring bank 1 unconditionally after an interrupted copy skips later page clears and causes visible pixel overlap. Verify both generated tile bytes and bank-2 bitmap bytes after page transitions.

### Camera-scroll-aware text map (2026-11-16)

The later village scene at `0x09C307` scrolls the background by 96 pixels while the dialogue text remains screen-relative. VWF now places tile-map records at columns `SCX / 8 + 2` instead of fixed column 2, preserving the two map-row bases and the frame tile ID contract. The PyBoy verifier `tools/research/verify_vwf_live_name_page.py` checks all 31 generated tiles byte-for-byte against the golden renderer, constrains map changes to the intended text cells, and confirms CGB map attributes and tile `F0` stay unchanged. A synthetic SCX 97 run checks fractional phase against golden bytes; the live scene itself runs at tile-aligned scroll.

### Post-prologue fallback and translation refresh (2026-11-16)

The three rows at `0x0A1EC3`, `0x0A1F72`, and `0x0A1F85` were native because their translated wording retained `{04D8}`, `{04E8}`, and `{05E806}` insertions whose values vary by game context. These individual English lines now use context-neutral wording (`HEY...`, `FORM CHANGED!`), so the build marks them for VWF while leaving the controls available elsewhere. The child-intro passage at `0x0A1D92` now reads `TWO BABIES, ONE / STRANGE NIGHT... / WHAT WILL THEIR FUTURE HOLD?` and fits the original slot. The earlier memory line at `0x0A1ADD` is now `OUR MEMORIES... / I WONT LET THEM FADE.` The house-name value at `0x00E653` is `MY HOME`, avoiding the previous truncation/typo `NARIHSE` while fitting its original seven-byte field.

On ROM SHA-1 `efc997b5f03a1ad6d6b0b4af117c482a6ea3f622`, the fallback audit reports 86 native pages and zero overflow; all three rows above are VWF eligible. The cold name-entry route now waits until text state 8 rather than treating a stable pointer during typing state 7 as completion. It records four following bank-40 pages with VWF active (`0x5A`), the marker checked (`0xA5`), complete visible text, and no empty page or crash; the final page `WHAT WILL THEIR FUTURE HOLD?` is fully visible. The route still ends before the later rows at `0x0A1EC3` and `0x0A1F72`, so those exact lines need a later story-route capture. `tools/research/verify_vwf_live_name_page.py` refreshes cached WRAM label bytes at `0xC993` from the current build before replay, then confirms `MY HOME HAS / FOUR ROOMS.` against golden tiles at SCX 96 and synthetic phase 97. The text-map bounds, CGB attributes, textbox border cells, and shared tile `F0` remain intact. Remaining fallback rows still need control-specific live traces and layout review; the 213 Japanese-looking candidates are not yet confirmed untranslated prose.

### Eight-character dynamic player name (2026-11-16)

The VWF width planner treats `{04D8}` as the eight-character player-entered name, independently of four-character child-name insertions and seven-character ROM names. The village route reaches `0x09C631` with the deliberate maximum-width input `AAAFLLLA`; `HI, AAAFLLLA!` uses 13 VWF glyphs, has visible ink, and preserves the frame map/shared `F0` tile. The stock-font English ROM shows the same synthetic input, confirming the value originates in the route's keyboard steps. Current ROM SHA-1: `1699dc0e1d0237ea42311ee9c16a7e22e89118b3`. Build totals are 9,345 VWF pages and 82 native fallbacks, with no native row overflow. Those fallback layouts and the Japanese-looking scan candidates remain under review.

### Follow-up: missed bank-27 dialogue and improved casino wording (2026-11-16)

Added the previously unextracted VOLT robot response at `0x06CBA7` and cough cues at `0x06E75D` / `0x06EB4D` to the script, then improved the compact sword/time line at `0x06CC90` and two longer casino episode speeches (`0x06EC53`, `0x06ED7A`). All fit their original ROM slots. The English wrap guard passes. Current VWF build `3dd4fac7a7104596d3a3dc2ebf58cdd6eaef0bb9` enables 9,369 pages; 82 cases still fall back due to controls/layout, with no slot overflow. PyBoy verifies the golden renderer and border invariants and completes all six general routes. The exact Origin/casino scenes are not represented in current checkpoints, so their in-scene text still awaits route-level verification. Static Japanese-looking candidates have dropped to 211; the remaining scan is noisy and needs live-screen classification.

### Follow-up: Origin script refinement (2026-11-16)

Updated `0x06FBCB`, `0x06FC4A`, and `0x06FD08` to improve Origin's invitation and explain MUSHIN clearly; fixed the previous `MUSIN` typo. The rows fit in place and satisfy the no-mid-word-break guard. Build SHA-1 `98689c84b257cf537570ae07d74ea3f2df09a6f5`; 9,363 VWF pages, 82 native fallbacks, no slot overflow. Full script checks, three-page VWF/wrapping fixtures, and all six QA routes pass. The actual Origin scene is still awaiting a deep-story save/checkpoint for live capture.

### Vertically scrolled dialogue rows (2026-11-16)

The saved village route also contains an upper dialogue frame. Pages 5–11 switch to `SCY=80`; the previous flush logic used lower viewport rows and put VWF pixels over the map. The flush now selects the text row pair from the live `SCY` threshold and the queue's upper/lower tile slot, then applies the camera scroll to reach the corresponding map row. The route shows those seven pages in the top frame, while the `SCY=0` pages keep their established lower placement. `progress_vwf_village.py` records all background-map rows, `SCX`/`SCY`, `WX`/`WY`, and checks the frame cells separately for each layout. Both layout checks preserve their frame map and shared `F0` tile.

The earlier Japanese-baseline checkpoint used SHA-1 `a4f90adafe208e4746598eacbbba7d193d8a3083` (4 MiB): 9,361 pages VWF-enabled, 66 native fallbacks, and zero source-slot overflow. Its source corpus scans reported zero untranslated rows and zero sentence-shaped candidates outside the corpus, but the noisy Japanese-glyph scan still needed live classification. Those build counts are superseded by the current audit above. A cold 1,800-frame PyBoy boot reached the title sequence without crashing; the route suite has since been rerun on the current ROM. The follow-up name-entry verifier inputs all ten punctuation/space keys and displays the non-ASCII period code `0xA1` as part of a child name through VWF.
### Memory-stone one-line prompts (2026-11-16)

The deeper house route exposed clipping in the top-screen sign box: `SAVE AND QUIT DATA VANISHES` and `WHEN YOU RESUME THE GAME` exceeded its one-line layout. The seven messages at `0x09C367` use concise single-line English while preserving the sequence: `REMEMBER MARK.`, `MEMORY STONE.`, `STAND TO SAVE.`, `TEMPORARY SAVE.`, `WIPED ON RESUME.`, `SAVE DATA HERE.`, `AT THIS STONE.` Both `translations.txt` and the later-applied hand repair in `manual.txt` carry the same wording. The latest PyBoy replay shows the revised memory-stone lines and following sign messages fully visible with VWF, golden tile output, and the top-screen border unchanged. The current build has 9,370 VWF pages and 63 native control/symbol/layout fallbacks, with zero overflow; see the current ROM hash in `docs/status.md`. The cold name-entry route still accepts `MELA` and renders four subsequent bank-40 pages through VWF without empty pages or a crash.

### Context-selected VWF insertions (2026-11-16)

The bank-0 `13CD` handler decodes `{05E8xx}` into a selector stored at `0xCAE3 + xx`; bank-9 `532F` resolves it through the shared table at `0x25354`. This table contains translated class and item labels. The renderer's dynamic control path already keeps VWF active through the insertion, but the classifier rejected these tokens. `CONTEXT_DYNAMIC_CONTROLS` recognizes the five individually verified forms and reserves the widest available translated label width (53 px). The PyBoy fixture seeds the three-byte record, confirms the resolved string, then checks golden tile bytes, both page transitions, border cells, and shared tile `F0`. The first pass kept pages with multiple insertions native because its chained fixture was incomplete; that limitation was removed and verified in the 2026-11-17 multi-context follow-up below.

On 2026-11-17, all five `{05E8xx}` forms passed the three-page PyBoy fixture with selector 89; `{05E8FD}` also passed selector 141 (`STR EARRING D`), the widest current equipment label. Every page matched its golden tile bytes, both border map checks and shared tile `F0` remained unchanged, and no crash occurred. This was the earlier single-insertion checkpoint (SHA-1 `7cd0d5b20e00bc135979152554391ebb3be42a88`, 9,359 VWF pages and 68 native). The current paired-insertion result and ROM hash are in the Native fallback audit above and `docs/status.md`.

### Expanded dialogue: 3,082 free redirect slots (2026-11-20)

Selected lines whose English needs more room than the source slot can be moved into a payload bank and redirected at
the text-fetch seam (`tools/vwf_expanded.py`, entries in `script/vwf_expanded_text.py`). The redirect table used to sit
in bank 5 at `0x7D90`..`0x7F80` (99 five-byte records), the hard cap on how many lines could be expanded. It now lives
in a free 4 MB extension bank:

| | |
|---|---|
| payload text | bank `0x91`, allocated from `0x4000` upward (125 entries use 10,830 bytes; 5,554 free) |
| table | bank `0x92:0x4200`..`0x8000` (room for 2,645 six-byte records, sorted by source bank since D64) |
| index | bank `0x92:0x4180`: address of the first record of each source bank, from the lowest one up |
| helper | bank `0x92:0x4001`, after the bank-id byte at `0x4000` |
| bank-5 stub | `0x7D90`: `DI; CALL 0x04F7; 01 40 92; EI; RET` (the old table area) |
| hook | bank 5 `0x4086`: `CALL 0x7D90` (was `CALL 0x7D20`) |

The helper cannot stay in bank 5: it reads the table from bank `0x92`, and mapping a bank swaps out `0x4000`..`0x7FFF`,
where the bank-5 code runs. The stub uses the game's own `CALL 0x04F7` trampoline (address + bank follow the call; the
trampoline at `0x0522` restores the caller bank). The helper, now running in `0x92`, far-calls bank-0 `0x163D` to read
one source byte; that call restores *its* caller bank (`0x92`) instead of bank 5, and the outer trampoline restores bank
5 before returning to the stub. Interrupts stay off from the stub's `DI` until the outer trampoline returns, because a
VBlank can remap the ROM in between. Bank `0x92` starts with `0x92` so the far-call frame reads the right bank id.

**Since D65 there are two table banks** of the same layout, because the whole script needs more records than one holds:
`0x92` for source banks below `0x20`, `0xAF` for the rest (`TABLE_BANKS`, `SECOND_TABLE_FROM`). The stub is now
`LD A,(C706); CP 20; JR NC,+9`, then the far call above for `0x92`, then the same for `0xAF`. Text banks run on into
`0xB0`..`0xBF` (`LATE_DIALOGUE_BANKS` in `tools/vwf_rom_harness.py`). The next two paragraphs are from before that.

The next capacity step, if needed, is a destination-bank byte on each record (6 bytes): the payload side is now the
limit (5,554 bytes, ~70 average lines), while the table has room for ~3,000. `tools/vwf_expanded.py` checks both before
writing.

Payloads are bump-allocated in **dict order** (`script/vwf_expanded_text.py`), not address order. Keep new entries
appended at the end: a mid-conversation savestate stores a text pointer into bank `0x91`, so inserting a line earlier
would move every later payload and strand the verifier checkpoints (`work/vwf/story_04c0_dispatch.state` broke this way
once). The 2026-11-20 widening batch is appended after the original 91 entries for that reason.
