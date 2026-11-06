# Menu and UI text (a second text system)

Status: **solved enough to translate** (verified by patch-and-observe). The dialogue engine is not used for menu
screens; they have their own data and renderer. Everything here was proven by patching a byte, booting, and reading the
background map, not by inference from the disassembly alone.

## Why the normal extractor misses it

`TEXT_BANKS`/`TEXT_REGIONS` hold 0x00-terminated strings drawn by the dialogue engine. Menu screens are drawn from
three different structures in **bank 4** (`0x10000`-`0x13FFF`) and the strings are never stored as a 0x00-terminated
string of character codes, so no extract row exists for them.

## The three structures

A menu screen is three tables in bank 4:

| Structure | Example (status screen) | What it is |
|---|---|---|
| **frame rows** | `0x11584` | 6 records of 21 bytes: `0x14` + 20 tile numbers. Each record is one *kind* of screen row (top border, plain row, divider row, bottom bar, bottom border). The screen repeats them to build the 18-row frame. |
| **row pointer table** | `0x11602` | 6 little-endian pointers to those records: `0x5584 0x5599 0x55AE 0x55C3 0x55D8 0x55ED`. Used by the screen's bytecode. |
| **text runs** | `0x1160E` | `[count][tile]...` runs, 11 of them for the status screen: the seven left-column labels, `LV`, `あと`, and the two HP/TP bar fragments. |
| **glyph list** | `0x11665` | A 0x00-terminated list of **character codes**. Glyph *i* in this list is uploaded to VRAM tile `0x40 + i`, and that is the number the runs and frame rows refer to. |

The frame row at `0x115D8` is the bottom bar and contains the text `40 41 42` / `43 44 42` - i.e. glyph slots 0,1,2 and
3,4,2 - which is why the bar reads フード / ガルド. **The bar's text lives in the frame row, not in the runs.**

## How the glyphs get into VRAM

`bank 0, 0x0959` is the upload routine. Its input is a byte stream of glyph codes; it copies `font(code)` into
successive VRAM tiles `0x40, 0x41, ...` and resets the slot counter at 32 (`0x20`). It is called through the far-call
trampoline `CALL 0x04F7` with the three bytes `59 09 04` = "address 0x0959, bank 4" - the *bank* argument matters
because the stream it reads lives in bank 4, while the code itself is fixed-bank 0.

The screen's own bytecode is in bank 4 at CPU `0x4146` (file `0x10146`):

```
10 146  CALL 0x04f7 / 3c 4a 0a      ; far call 0x4A3C bank 0x0A (screen setup)
10 14C  LD HL,0x5661                ; the glyph stream, in bank 4
10 14F  CALL 0x04f7 / 59 09 04      ; upload it
10 155  CALL 0x459b                 ; draw frame + runs
10 158  CALL 0x43e5
10 15B  LD B,3 / ... CALL 0x4412    ; three more rows
```

`0x04F7` is a far-call trampoline: it rewrites its own return address to the inline `[lo hi bank]`, pushes `0x0522` as
the return stub, and `0x0522` restores the previous bank. `[CALL 0x04F7][3 bytes]` is therefore a 3-byte far call.

## Evidence (patch and observe)

Each row was produced by booting `work/states/gameplay_en.state`, pressing **B** (this is what opens the pause menu;
**START opens the world map**, which cost time to discover), and diffing the 32x20 background map at `0x9800`.

| Patch | Result |
|---|---|
| `0x1160F..11` `45 46 47` -> `62 62 62` | とくぎ renders as **AAA** - the run table is the layout source |
| `0x11669..6B` `C4 B8 08` -> `53 53 53` | とくぎ renders as **SSS**, and every other use of と/く/ぎ changes too - the glyph list is the glyph source |
| run 0 count 3 -> 5 (`03 45 46 47` -> `05 45 46 47 45 46`) | five glyphs are drawn at columns 2..6 - **runs can be lengthened**; the 5th lands in the free column before the divider |
| zero `0x11650..0x11660` | screen unchanged - 17 bytes of slack after the last run the status screen uses |
| zero `0x1163A..0x1164F` | screen unchanged - the `DEBUG`/`ABCDEF` runs there belong to another (debug) screen |
| paint `0x1163A..0x1164F` all to `0x62` | **0 map cells change** - those runs are not drawn on this screen |
| zero `0x1162E..0x11639` | whole screen blank - zeroing a run count is fatal, so padding must use valid runs, never 0x00 |

The box frame template row `05 0F 0F 0F 0F 0F 0F 09 0F 0F 0F 0F 0F 0F 0F 0F 0F 0F 0F 06` occurs **once** in the ROM,
at `0x11585`, which is how the frame table was found rather than guessed.

## Layout facts

- The status screen is 20 tiles wide (160 px, `SCX=0`), 18 rows.
- Left box: border column 0, cursor column 1, **text columns 2..6**, divider column 7. So an English label gets **5
  tiles**; a 6-letter word would sit under the cursor.
- Right panel: columns 8..18 (portrait at 10..13, `LV` at 15..16, `あと` at 12..13).
- Run positions are assigned by the screen bytecode, not by the stream: runs 0..6 land at `(1,2) (3,2) ... (13,2)`,
  run 7 at `(1,15)`, run 8 at `(2,12)`, runs 9,10 at `(3,8)` and `(4,8)`.
- `0x00` is not a safe filler in the run stream (see the last row of the evidence table). Padding runs must be real.

## Translating a screen

1. Decide the English text, keeping each run inside its column budget.
2. Build the glyph list from the characters used (slot *i* -> tile `0x40+i`), 32 slots maximum.
3. Rewrite the frame rows that contain text (the bottom bar) to use the new slots.
4. Rewrite the runs, keeping the same **number** of runs (positions come from the bytecode).
5. Verify by booting to the screen and reading the map, then by screenshot.

`tools/menu_patch.py` does 2-4 with validation; `script/menu.py` holds the translated data. **It is not wired into the
build and refuses to write without `--experimental`**, because step 4 is not solved yet - see below.

## The end-to-end attempt, and why it garbled (do not repeat)

Writing the glyph list, the 7 English labels and the bottom bar was tried and **garbled the screen**: row 1 drew
`SKILL` correctly and every row after it showed raw ROM bytes as tiles.

What that proves: the run table and the screen's **row table are addressed together**. The original screen draws
correctly with the runs occupying `0x1160E..0x11639` (44 bytes); replacing them with 54 bytes moved whatever the screen
reads its later rows from, and the map came out as glyph-list bytes (`4D 4E 4F 50 ...`) and run bytes.

So the missing fact is *not* the run format (runs are `[count][tile]...` and lengthening one works - see the evidence
table) but **where the screen's row table starts and whether it is found by a pointer or by "after the runs"**. The
next session should settle that before touching the runs:

- Candidate row tables in bank 4 are the `0x14`-prefixed 21-byte records. A scan for `0x14` + 20 tiles with a
  border tile in the last position finds 80 of them, including `0x11584`, `0x11599`, `0x115AE`, `0x115C3`, `0x115D8`,
  `0x115ED` (the six the pointer table at `0x11602` names) and then another sequence at
  `0x1169E, 0x116B3, 0x116C8, 0x116DD, 0x116F2, 0x11707` - very likely the status screen's body rows.
- Read the bytecode at `bank 4, CPU 0x459B / 0x43E5 / 0x4412` (file `0x1059B`, `0x103E5`, `0x10412`). `0x459B` walks
  the pointer table at `0x5602` and is the frame painter; `0x4412` is called three times with `A = 3-B`.
- The cheapest decisive tool is a real watchpoint on a map byte while the screen paints. **PyBoy cannot do it**
  (`hook_register` is execution-only), and the binjgb harness in `tools/gbdbg/` can (`watch 0x9802 2000000`), but it
  has to reach the menu by replaying the intro - there is no PyBoy-state to binjgb-state conversion. That replay is the
  one cost this round did not pay.
- Keep the run stream's **total length identical** until the addressing is known; that is the only configuration the
  experiment did not try, and it isolates "length" from "content".

## Still unknown

- Which other screens use which tables. The pause menu has at least: the status tab (above), a skills tab, an
  equipment tab, an items tab, a party tab, a tactics tab, plus the status-detail and personality sub-screens, the
  yes/no prompt, and the battle command panel. Each needs its own glyph list and runs located the same way.
- How a screen is *selected* (which bytecode routine owns which table). The safest method found so far is to search
  the ROM for the frame row, or for the run pattern, and then A/B test.
- The `0x14` header on each frame record and the exact meaning of a run count; both were treated as opaque and
  preserved.
