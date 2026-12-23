# Menu and UI text (a second text system)

Status: **solved enough to translate** (verified by patch-and-observe). The dialogue engine is not used for menu
screens; they have their own data and renderer. Everything here was proven by patching a byte, booting, and reading the
background map, not by inference from the disassembly alone.

## The small font in menus (D57, bold since D61)

The rest of this page describes the original structures and the 2 MiB base. The main build changes only how they are drawn;
the number of cells stays the same, so no layout moves.

| Text | Original route | Main build |
|---|---|---|
| Printed strings (names, descriptions, messages) | bank 0 `0x1236`/`0x123F`, one tile per letter | `tools/menu_text.py`, bank `0xA0`: letters packed side by side. Two spaces or code `0x7E` start a new column |
| Fixed labels (tile numbers in runs and frame rows) | glyph list uploaded by bank 0 `0x0959` | `tools/label_tiles.py`, code and tables in bank `0xA1`, pictures in `0xA3` and `0xA4`: after the upload, pictures of whole labels replace the letters. Labels: `script/menu_labels.py` |
| Letters drawn singly (name keyboard, digits) | font sheet `2A:590B` | the sheet itself holds the small capitals, `menu_text.shrink_sheet`; its digits are the original ones |

- **Extra tiles (D61).** The bold letters are wider, so some pages draw labels into tiles outside their own glyph list: `extra` in
  `script/menu_labels.py`. Each was found free by filling it with a marker and walking the page with random buttons: the marker
  never appeared and nothing overwrote it. The field reloads `EC`-`F5`; `DB`-`DE`, `FE` and `FF` keep the label pictures after the
  menu closes, and nothing was seen to use them. Prove a new tile the same way before adding it.
- **Descriptions** are two rows of 16 tiles, one string with the second row at letter 17. The spaces between the rows must stay, so
  `vwf_rom_harness.VWF_FIXED_UI_ROWS` and `form_descriptions.entries` keep the dialogue step away from them. The printer
  blanks the rest of the second row; the original left the end of the previous description there.

- `script/menu_casing.py` lists the strings that get small letters; `tools/menu_case.py` converts them. Default names and typed
  answers must stay in capitals: the game compares them with the player's input.
- Codes `0x61`-`0x7A` are a-z in ROM text and kana in RAM text, as in dialogue. A capital in a RAM name that directly follows
  another letter is drawn small.
- The graphics queue is `C200`-`C4FF`, position in `C6BC`. The fullest page seen reaches `C3C7`.
- **Fields (D58).** The caller passes the field width in `A`, stored in `C718`. Up to 11 tiles, or any width with bit 7 set, the
  printer stops moving on when the field is full, so text packs into it. From 12 tiles it wraps. With 0 every letter takes a
  tile, except inside a name that a control code inserts (`C717` not 0). `tools/menu_names.py` measures names per field:
  lists 8 tiles, costume headers and the enemy panel 7, personality 5.
- **Battle message box**: `46:57A5` opens it, `46:5824` closes it; both size it with `measure` in bank `0xA0`. Messages with a
  name are built by `48:4001` (stolen item) and `48:4059` (status) in RAM at `menu_text.MESSAGE`; the original buffer `D908`
  holds 20 bytes. RAM text cannot hold a-z, so the copy writes capitals. Message table: `48:4145`, four bytes each.
- ROM text code `0x7D` goes to tile 6 of the row (battle command menu).
- To see any page: open the pause menu and set `CAD7` (page number, 1-28) before `0A:4F0D` reads the table at `4FAF`.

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

`tools/menu_patch.py` does 2-4 with validation; `script/menu.py` holds the translated data, and the classic stage
`tools/build_classic.py` (run automatically by the main `tools/build.py`) invokes it after `insert.py`. The status
screen is done this way.

### The status screen, worked example (done)

| what | where |
|---|---|
| glyph list | `0x11664`, codes, `0x00`-terminated; the code list is 36 long but the uploader's window is **32** slots |
| runs | `0x1160E`; 11 runs: the 7 left labels, `LV`, `あと`, two HP/TP bar fragments |
| display list | `0x2809F` in bank 10: seven `01 <dst16> <src16>` records, `0x00`-terminated |
| code refs | `0x1052F`, `0x10540`, `0x10551`, `0x10562`: `LD HL,<run>` immediates for the four runs the list does not cover |
| frame rows | `0x11584`, six 21-byte records; record 4 is the bottom bar |
| counter fields | `0x103EF`/`0x103F1` (food: width 5 at `0xD447`) and `0x10407`/`0x10409` (gald: width 6 at `0xD450`) |

English used: `SKILL EQUIP ITEMS PARTY TACT STATS QUIT`, `LV`, `NEXT`, `FOOD`, `GALD`. The left box gives text columns
2..6 (five glyphs); the two counter fields were narrowed by one column each so the four-letter labels fit.

`save`/`load` note: the counter fields are drawn right-aligned into a fixed number of columns starting at a fixed buffer
address, so a label can only grow by shrinking the number field next to it.

### Finding a screen's tables (the remaining screens)

Every menu screen uploads its own glyph list through `LD HL,<list>` plus the far call `[CALL 0x04F7][59 09 04]`
("call 0x0959 in bank 4"). A scan of the ROM for that 6-byte sequence gives every screen's glyph list, and the list's
characters spell out the screen's text - which identifies the screen without guessing:

| glyph list | screen (from its own characters) |
|---|---|
| `0x11664` | **status menu** - フード ガルド とくぎ そうび どうぐ たいれつ さくせん つよさ ちゅうだん - **done** |
| `0x117AA` | skills detail - 特技をつかう / なにもありません |
| `0x118CD` | equipment detail - そうび バッジ アクセサリー コスチューム こうげき ... |
| `0x119D3` | items - どうぐ つかす てる しょじ なにもありません |
| `0x11CC6` | status detail / personality - つよさ すなお ひょうきん ねっけ ダーク もやり ... |
| `0x11A93` | formation - たれつ リーダ |
| `0x12356` | battle panel - アイテム LV EX ガルド ぞくせい こうげき ... |
| `0x12D87` | generic UI - `+-○✕↑↓→←` はい いいえ H P T |
| `0x1155A` | title / start menu - はじめから つづきから ちゅうだん (the title's *baked art* - the logo and the red subtitle box - is not a glyph list at all: see [graphics.md](graphics.md)) |
| `0x11DC9` | save prompt - データをセーブしますか? |
| `0x1210F` | shop - かう うる へらす ふやす |
| `0x12B95`, `0x12440`, `0x12CB7`, `0x12D72`, `0x1215B`, `0x11E27`, `0x11F88` | other panels (sound test, Druaga floors, name entry kana table, ...) |

Text reaches the screen in **two** forms, and both are a 2-byte immediate pointing at a run in bank 4:

* a **display list**: `01 <dst16> <src16>` records, `0x00`-terminated, `dst` in the screen buffer at `WRAM 0xD243`
  (row, col = `divmod(dst - 0xD243, 0x20)`);
* a **direct call**: `LD HL,<run>` / `LD DE,<dst>` / far call `[CALL 0x04F7][FE 52 04]` ("draw the run at 0x52FE in
  bank 4").

So the mechanical recipe for one screen is: list its sites (both forms), decode each run with that screen's glyph list,
substitute English, and write the new run - **re-pointing the immediate** if the new run is longer than the old one. A
run may be relocated freely: the site is the only thing that addresses it.

Two ways to get the site list without reading the bytecode:

1. `tools/menu_scan.py --glyphs <list>` lists display-list records; extend it to the `FE 52 04` form for the rest.
2. **Hook the draw helper at runtime.** `PyBoy.hook_register(4, 0x52FE, cb)` fires on every draw while a screen paints,
   with `HL` = the run address and `DE` = the buffer position. That is the fastest inventory: navigate to the screen and
   log `(HL, DE)`. The site for each is then found by searching the ROM for the run's two address bytes.

### Page tabs

Each content page shows its own name in a small tab at the top left (the tactics page shows さくせん). The tab is a
**frame record** with the glyph tiles baked in - `14 0E 88 89 8A 8B 0E ...` at `0x11AA4` for tactics, `14 0E AA AB AC 0E`
at `0x1190F` for formation - and the characters come from the page's own small glyph list, uploaded with a prefix that
sets the base tile (`20 01 68` puts the tactics list's glyphs at tiles `0x88..`; the status list starts at `0x40`).

So a tab is translated by **replacing the glyph codes** in that list: the same tiles then render different characters.
The cell count is fixed by the frame record, so the English must have the same glyph count. `script/menu.py`'s
`LITERALS` does this - it checks the old bytes against the Japan dump and the length against the box:

| page | tab list | glyphs | cells | English |
|---|---|---|---|---|
| tactics | `0x11B47` | さくせん | 4 | `TACT` |

Verified on screen: the tactics page now reads `TACT` with its (already English) body intact.

### Per-page glyph base tile

A page's glyph list is uploaded with a `20 01 NN` prefix, and `NN` sets the **base VRAM tile** for slot 0. Most screens
use `0x40`, but not all: the items page (`0x119D3`) starts at `0xA7`, so its どうぐ tab is tiles `AA AB AC` and its
つかう/すてる submenu is `AD AE AB` / `AF B0 B1`. The base is derived from the tab tiles and the known slot of the page
name (どうぐ is slots 3,4,5 in that list, and the tab is `AA AB AC`, so base = `0xA7`).

So **always pass the right base** when decoding: `tools/menu_sites.py --glyphs 0x119D3 --base 0xA7`. Assuming `0x40`
silently decodes another page's runs as this page's text.

#### The prefix is data: base tile = prefix[0] + prefix[2] (measured, every list)

The 3-byte prefix is **not** glyphs and **not** `0x20 0x01 <base>`. It is `<x> 01 <y>` and the base tile is the low byte
of `x + y`. Verified against every list whose base is known independently:

| list | prefix | `x + y` | base tile | confirmed by |
|---|---|---|---|---|
| title / start menu | `20 01 30` | `0x50` | `0x50` | rows draw at `0x50..0x57` |
| items | `20 01 8A` | `0xAA` | `0xAA` | appended `I` landed on `0xD6` |
| equipment | `20 01 6D` | `0x8D` | `0x8D` | `so-u-bi` tab is `8D 8E 8F` |
| skills | `20 01 82` | `0xA2` | `0xA2` | `特技` tab at `A2..` |
| status detail | `20 01 69` | `0x89` | `0x89` | `つ` of `つよさ` is `0x89` |
| formation | `20 01 24` | `0x44` | `0x44` | `たれつ` tab is `44..` |
| **shared generic UI** | `E0 01 10` | `0xF0` | `0xF0` | `+` on `0xF0`, `は` on `0xF8` (VRAM read) |
| load / save-file | `76 01 0C` | `0x82` | `0x82` | `デ` on `0x82` (VRAM read) |

Consequence: **writing letters over a prefix byte moves the whole list** and garbles every tile it owns. It happened once
while probing this (the generic list's `0xE0` was overwritten with a letter, base became `0x5E`), which looks exactly like
"the renderer ignores my change" - every tile the list owns stops matching the font sheet. Treat the prefix as data.

### The はい / いいえ confirm widget: three shapes, one set of slots

The pair is neither a run nor a string. It is baked into rows as tiles and drawn from the **shared generic UI list**
(`0x12D87`, base `0xF0`), where `は`/`い`/`え` are slots 8/9/10, i.e. tiles `0xF8`/`0xF9`/`0xFA`:

* narrow box `0x1138A` / `0x11395` - 6-cell records, yes at cells 2,3, no at cells 2,3,4;
* wide box `0x1149F` / `0x114C8` - 20-cell records, yes at cells 16,17, no at cells 16,17,18;
* a **third widget draws the same tiles from code**: the in-game `SUSPEND THE GAME?` confirm reads `F8 F9` at the cursor
  and `F9 F9 FA` two cells to its right, yet the triple `F9 F9 FA` (and every row template containing it) is **absent
  from the whole ROM**, so this one is composed at runtime. `work/sweep_box.py` bisects for it (zeroing
  `0x10000-0x10400` stops the box drawing at all, so the widget's code is in that region).

Every shape addresses the **negative** answer as `slot9 slot9 slot10`, so it always doubles its middle letter - which no
English word does, and only は/い/え are free (H/P/T are the HP/TP labels: `02 FB FC` / `02 FD FC` on six screens, and
the rest are menu/d-pad glyphs). With the middle slot blanked, the two answers become `Y` and `N`: the row boxes read
`Y` / `N` left-aligned, and the code-drawn box reads `▶Y ... N`. `YES`/`NO` would need five distinct slots.

**The pair is translated** (`script/menu.py`'s `BYTES`, sharing the list with the message below). It was blocked for a
while by one consumer: the "you suspended the game" message drew `は`/`い`/`え` from these three slots, so turning the
pair on rendered `Nらんでください` / `きNてしま`. That message is now English (see "Menu messages"), no run references
`F8..FA` any more, and the pair is enabled. Still worth knowing: the code-drawn widget (the in-game `SUSPEND THE GAME?`
box) also addresses slots 8,9,10 directly, so `は い え` cannot be freed for a longer `YES`/`NO` until that code is
found.

### Menu messages: a glyph list plus one run per line

The "you suspended the game" text is not a dialogue string and not a row table. It is:

| | |
|---|---|
| `0x127F4` | `0x00`-terminated **glyph list**: glyph *i* is uploaded to tile `0x20 + i` |
| `0x12770`-`0x127E0` | 8 count-prefixed **runs** of tile numbers (`tile = 0x20 + glyph index`) |
| `0x127E3` | 8 x 16-bit pointers to those runs |

To translate one: replace the glyph list with the English text's distinct characters (21 of them here, 35 in Japanese),
then rewrite every run so each line's cells index the new list. Run counts are fixed by the box layout (15,15,13,9,14,
11,16,14 here), so pad each line with the space glyph; the whole message fits 8 lines. Old bytes for every run were
validated against the Japan dump by `menu_patch`, which refused one off-by-one while doing it.

### The start menu composes small kana as separate glyphs

The title screen's start menu (`さいしょからはじめる`) is one run of **ten** tiles at buffer row 1, columns 2..11:
`50 F9 51 52 53 54 F8 55 56 57`. The `F9` and `F8` are the small ょ and the dakuten, drawn as their own glyphs, so the
run is longer than the character count. Any translation has to be written as the same kind of tile sequence for the
slot layout of that page's list, not as characters.

### Glyph lists are NOT capped at 32 slots (corrected)

An assumption carried since the status screen - that the uploader wraps after 32 glyphs, so a list cannot be extended -
is **wrong**. Verified by experiment: the items list was relocated to free bank-4 space, eight letter codes appended,
and the upload call re-pointed. The appended glyphs landed at tiles `D6..DD` (= base `0xAA` + 44..51) and tile `D6` came
back byte-identical to the font's own `I` tile.

Consequence, and it is the fix for the pages that would not translate: a page that packs its words tightly can be given
**dedicated letter slots appended past its existing glyphs**, and only the tab/submenu row re-pointed at them. Every
other word keeps the slots it had, so nothing else moves. The three failed attempts at the items page (shared `う`,
shared `ア`) were working around a limit that does not exist.

### Finding a screen's draw sites: hook the helper, don't search for tiles

Searching the ROM for a row's tile sequence finds *data copies*, not the code that draws it - which is why writing the
`つよさ` tab's `89 8A 8B` at `0x11AA7` and `0x11AAD` changed nothing on screen (round 32). The reliable method is to hook
the bank-4 draw helper at CPU `0x52FE` and log `HL` (run) against `DE` (destination):

    work/drawsite.py     # logs (row, col) -> run address for every draw on the current screen

`DE` has to be composed from `D` and `E` (PyBoy exposes no `DE`). Run it on the status-detail screen and it prints, for
example, `row 14 col 09 run 0x11C84`, confirming the `LIFE EXP` run directly.

Two results worth knowing from that run:

* The status-detail screen issues only **13** draws through the helper, at cols 15/12/8 - so the left-hand labels and the
  tab are **not** drawn as runs at all. They are built elsewhere (the tab row is not present in the ROM as bytes, so
  something composes it), which is why tile searches for them fail.
* `なりきりし` is the run `03 B8 B9 FC` at `0x11C77` - only three tiles, with `FC` an icon tile, so the five characters
  seen on screen are not five tiles.

### 0x00 inside a run can be a placeholder, not a space

The skills page's help rows look like runs of 17/16/15 tiles, and rewriting them renders the words but garbles
individual letters (`T? ?S? A SKILL`) - identically whether the list is relocated or not. The cause, found by comparing
each VRAM tile against the font sheet: **the `0x00` bytes in those runs are placeholders that the engine overwrites with
dynamic content** (the registered-skill icons). Measured on the finished screen:

```
run  @0x11765: 00 00 B9 00 B9 00 AF A2 AD BA A3 BB BC A5 A8 A9 F8
buffer row 14: 9A B9 9B B9 9C AF A2 AD BA A3 BB BC A5 A8 A9 F8
                      ^^    ^^    ^^   the three 00s became icons 9A/9B/9C
```

so the non-zero tiles line up exactly and only the placeholders differ. Consequence: on such a row the English must be
written **around** the placeholders (leave `0x00` where it is), and the usable cell count is smaller than the run length
(row 14: 13 usable of 17; row 16: 14 of 16).

This also explains why three separate attempts across rounds 6, 7 and 18 failed the same way: it was never a slot or base
problem. Measure a row this way before rewording it:

    work/glyph_id.py   # buffer tile -> VRAM bytes -> match against the font sheet -> character

### The end-to-end attempt that garbled, and what it taught

The first attempt rewrote the runs **without re-pointing the display list**, and every row after the first came out as
raw ROM bytes. That is what identified the display-list mechanism: the play had been assuming the runs were read
sequentially. Keep this in mind when changing run lengths - the failure mode is unmistakable (the map shows glyph-list
bytes such as `4D 4E 4F 50`).

### The in-game confirm box (はい / いいえ): a code-drawn pair with its own 3-code string

This widget is **not** drawn from a glyph list, a run, or the shared UI list's slots 8..10 - which is why every search
that started from those places failed. It is a string printed by the text interpreter, with a tile base the caller
chooses:

| address (file) | meaning |
|---|---|
| `0x14242` (bank 5, CPU `0x4242`) | "print the pair": `LD (0xC700),A` (A = the tile number of the first glyph), `ADD A,3` -> `0xC747` (the first free tile after the pair, where the description starts), `0xC745 <- DE` (the caller's back-reference), then `LD DE,0x4262` and `CALL 0x123F` |
| `0x14262` | the pair itself: `CA B2 B4 00` = は い え - a 3-code, `0x00`-terminated string **inside bank 5's code** |
| `0x123F` (bank 0) | the text interpreter. `0x14C5` copies `font(0x590B + code*16)` to VRAM tile `0xC700`; `0x158F` stores that tile number in the page buffer at `0xC6CA`, bumps column `0xC705` and `0xC700` |
| `0x2EFDE`, `0x34748` | the only two far-call sites (`CALL 0x04F7` + addr + bank) that reach `0x4242`: bank 11 with `A=0xDD`, bank 13 with `A=0xD8` |

So the pair lands in three **dedicated** tiles (`0xD8..0xDA`, or `0xDD..0xDF` for the other caller) and never in the
shared list's slots 8..10, and the widget composes two labels from the three glyphs: **yes = `[g0][g1]`, no =
`[g1][g1][g2]`**. Measured on `work/states/prebox.state`: map row 11 cells 17,18 and 24,25,26 hold tiles `D8 D9` /
`D9 D9 DA`, and the cursor (tile `0x02`) sits at cell 16 for yes and 23 for no. That doubling is why no English word
fits there and the three codes are `Y`, blank, `N`.

Two corrections to earlier notes, each of which cost a session:

* **`CA B2 B4` does occur in the ROM** - five times. The one that matters is `0x14262`. The older "never occurs" was a
  claim about the regions that had been searched, not about the ROM.
* The pair's tiles are **not** a glyph-list upload (`0x0959`) and **not** left over from an earlier screen: this routine
  prints them when the game starts. That is why patching the three string bytes changes them, and why a savestate -
  which restores VRAM - can never show the change.

Recipe that verifies this without a watchpoint:

    work/pair_fix_test.py --bytes "41 42 43"    # scratch ROM: patch the three codes, read tiles D8/D9/DA at game start
    tools/research/preview_cached_page.py --state prebox --tiles D8,D9,DA --bytes "59 20 4e"
                                                # write the wanted glyphs into those tiles on a box state and press A:
                                                # the page is cached, so the box renders what the patched ROM would

### VRAM tile addressing: the tile table is SIGNED unless LCDC bit 4 is set

This one wrong assumption invalidated a whole family of readings, so it comes before the status-detail page. The menus
(and the in-game screens) run with LCDC `E3`/`E7`, i.e. **bit 4 clear**, which selects the signed tile table at `0x8800`:
the data for map tile *n* lives at

    addr = 0x9000 + int8(n) * 16            (= 0x8800 + ((n + 0x80) & 0xFF) * 16)

For `n >= 0x80` that is the familiar `0x8000 + n*16`, which is why every earlier probe worked on high tiles (the dialogue
box, the description rows, the appended letter slots) and failed on low ones - so `work/probe_ui.py` read the status-detail
class-name tiles (`0x50..0x57`) at the wrong address and reported "matches no font glyph", and the handoff concluded that
no upload supplied them. It now resolves the address through LCDC bit 4. `work/glyph_id.py` had the same bug.

### The status-detail page: form names and the requirement label

The page prints, on row 14, the character's current **form name** (cells 1..8, tile base `0x50`) and a **requirement
label** (cells 9..16 or 11..17) followed by a value:

| address (file) | meaning |
|---|---|
| `0x31686` (bank 12, CPU `0x5686`) | `LD A,(DE+0x15)` -> far call `0x40A9` -> `LD D,H / LD E,L / LD A,8` -> `CALL 0x1236`, i.e. resolve the form id and print the name at base `0x50` |
| `0xC0A9` (bank 3) | the resolver. Ids 1..`0x63` index the pointer table at `0xC18C`, `0x64..0xC7` index `0xC3A0`, and anything above indexes `0xC5B0`. It also returns `A=3` |
| `0xC18C`, `0xC3A0`, `0xC5B0` | the three form-name pointer tables (16-bit CPU addresses; 67 / 67 / 20 entries). Because they are pointer tables, a longer English name only needs its pointer moved |
| `0x316A2` (CPU `0x56A2`) | draws the *form-level* label run (`LD HL,0x5C66`, i.e. file `0x11C66`) at buffer `0xD40E` = row 14 col 11 |
| `0x3172D` (CPU `0x572D`) | draws the *life-experience* label run (`LD HL,0x5C84`, file `0x11C84`) at `0xD40C` = row 14 col 9, then a 2-cell number at `0xD414` (cells 17,18) |
| `0x316B6` (CPU `0x56B6`) | writes the form-level *value* as one tile at `0xD415` (cell 18) |

Layout budget, measured: **name 1..8, gap, label, value 17..18, box border 19**. The longest Japanese form name is 7, so
the original always leaves one blank cell after the name; an 8-letter name fills the field and fuses with the label
(`NARIKIRILIFE EXP 0`). That is why the life-experience label is now `LIFE XP` (7 cells) drawn one cell later, and why
`NARIKIRI` (the glossary's rendering of なりきりし) still fits.

Two quirks that are **original behaviour, not regressions**: short form names leave the previous screen's glyphs in the
rest of the 8-cell field (`UKYKLUE` on KLUE's page - the Japan dump shows `ウキュKLUE`), and the field's stale cells come
from the character-name row because both print into tiles `0x50+`.

### The map screen's place names (a pointer table, not a glyph list)

The **world map** and the **location banner** that appears when entering an area both print a place name; the banner is
the same widget, so the two cannot be measured separately. Its text is an ordinary 0x00-terminated **code string**, and it
is printed the way dialogue is printed - one glyph per BG tile, uploaded from the font - so **any code works, ASCII
included**. That is why the house's banner reads `NARI HSE` on this build: that name is an ordinary dialogue string
(`なりきりハウス` at file `0x0E653`), already translated long before this screen was looked at.

The names of the world's locations live in **bank 1**:

| | |
|---|---|
| `0x4DE7`..`0x4EC8` | 33 consecutive 0x00-terminated name strings: まじょっこの塔, かぜのたに, ほのおのどうくつ, ... , オリーブ村, ... , はこのなか, then バッジ / アクセサリー / をみる |
| map records | each map's record carries the name as **`17 x y 22 04 <lo hi 01>`** (or `24 08` instead of `22 04`); 61 sites in the table at `0x6D80`..`0x7420` |
| `0x32613` | a **30-entry 3-byte pointer array**, one entry per name in table order |

`script/repoints.py` owns the translation (applied by `tools/repoint.py`). Two rules, chosen for what cannot corrupt data:

* a name whose English fits the Japanese byte length is written **in place** and zero-padded, so **no pointer moves**;
* a name that needs more room is moved into bank 1's **zero tail at `0x79A0`** (1632 bytes; the bank's last used byte is
  `0x799F`), and each site that addressed it is rewritten only after the old three pointer bytes are checked byte for
  byte. The record shape and the array bounds are what identify a real site, so a coincidental byte match is not patched.

Three facts cost time and are worth keeping:

* **The banner is 8 characters wide in practice.** The field is about fourteen cells, but the original names are 2..8
  glyphs and the player's state shows an 8-cell field, so English is capped at 8. Because English needs the suffix
  (`FIRE CAVE` is 9), the names are the distinctive word only: `FIRE`, `WATER`, `SPIRIT`, `WITCH`, `OLIVE`, `EUCLID`.
* **`バッジ` / `アクセサリー` / `をみる` at `0x4EB8`-`0x4EC3` are not map names.** No map record and no array entry addresses
  them, so they belong to a feature nobody has located; they are deliberately left Japanese rather than guessed at.
* **The names are not in the dialogue corpus.** They are byte-identical between the Japan dump and the build, which is
  how they were found: the player's Japanese `オリ-ブ村` had to come from a copy our translation had never touched.

### The map screen's floor indicator (five tile runs + a glyph table)

Below the place name the map prints the floor as `<n>かい / <total>` (`2かい / 8` on the Witch Tower). This line is
neither a dialogue string nor part of the place-name table:

| | |
|---|---|
| live code | bank `0x0C:0x5F44`, called from the map routine at `0x0C:0x5CA5` when `0xD246` != 4 |
| layout index | `0x65E9 + (area - 9)` for areas 9..29: `0` = `<n>かい`, `1` = `ちか<n>かい`, `2`/`3` = `<n>エリア`, `4` = `<n>フロア`; the value jumps through the word table at `0x5F91` |
| floor total | `0x65FE + (area - 9)` (Witch Tower = 8) |
| tile runs | `0x666A`..`0x667C`: `count, tile...` records copied by `0x6024` to `0x982A`..`0x982F` |
| number | drawn right-aligned in two cells by the far call `CALL 0x04F7; 8D 4A 01` (bank 1 `0x4A8D`, width in `A`, destination in `HL`, value in `DE`) |
| glyph list | descriptor `0x667D`: prefix `20 01 18`, then the 10 font codes at `0x6680`..`0x6689`; uploaded by the glyph-list routine at bank 0 `0x0959` (called through `CALL 0x04F7`) into map-font slots `0x38`..`0x41`. Only this screen uses the list. |

The digits/slash are always-resident font tiles (`tile = code - 0x1B` there), so only the kana needed English.
`script/repoints.py` rewrites the five runs and the 10 codes together and keeps every run's byte length, so no pointer
moves: `2かい / 8` -> `2F / 8`, with `ENTR` (entrance), `B 2F` (basement), `ARE` (area) and `FLR` (floor) for the other
layouts. Guard: `tools/check.py` ("dungeon map floor indicator is English"); runtime: PyBoy
`tools/research/verify_map_floor.py` replays all five layouts from `work/vwf/tw8_end.state`.

### The narikiri change menu (the DRESSKIT item) - solved for the list and detail pages

Reached in-game by using the `DRESSKIT` item (ITEMS -> ITM -> DRESSKIT -> USE -> Y). Its data is a self-contained block in
bank 4:

| | |
|---|---|
| frame rows | `0x1295F`, ten 21-byte records (0x14 + 20 tiles) |
| row pointer table | `0x12A31`, ten little-endian pointers to those records |
| runs | `0x12A45`-`0x12AD3`: stat labels, CP, `CANNOT`, `PARAMS`, `BACK`, `NEEDED`, the requirement header, `NOTHING` |
| glyph list | `0x12AD4`, prefix `20 01 83` -> base tile `0xA3`, 56 glyphs, `0x00`-terminated; uploaded by `LD HL,0x6AD4` at `0x21042` |
| code | bank 8: `0x5B88` (header/label), `0x5C90` (party row copy), `0x5D4A` (copy four name tiles from `E0`/`E4`/`E8`) |
| name printer | bank 10 `0x5429` (pause panel, called from `0x537B`); the popup does **not** call it |

The list rows' five-dot separator is not a run: code at `0x21D1B` writes the hardcoded tile `0xDA`, which is the glyph
list's slot 55 - keep that slot as `・` when replacing the list. The frame row at `0x12974` carries the tab and the three
header options; the blanks at columns 12 and 15 are the cursor cells (the cursor positions follow the spaces).

The `LD HL,0x6AD4` operand is at `0x21043`, not `0x21042`: writing the operand at the opcode address replaces `0x21`
and silently skips the upload. This cost the first translation attempt (the screen drew the item menu's stale tiles).

The SEE option opens a separate costume-encyclopedia draw path that is not part of this table block; it still has a
partly Japanese/icon description line.

### Which screens are still Japanese: the census (`tools/research/text_census.py`)

Finding these structures one play-tester report at a time is what made every beta spend a session on one screen. The
census finds them all mechanically. It locates a glyph list by the uploader seam (`CALL 0x04F7` + `59 09 04`, with the
`LD HL,<list>` immediate in front), and - the detail that cost the first attempt - the list is in the bank named by the
**far call's own operand (4)**, not in the caller's bank: the per-screen bytecode sits in banks 5, 8, 9, 10, 11, 13 and
14 and still uploads a bank-4 list. Reading the caller's bank finds only the three screens coded in bank 4.

It then treats every `[count][tile]...` sequence in bank 4 that is **actually addressed** (a code immediate, a
display-list `01 dst src` record, or a run of >= 2 window pointers) as a run, and decodes it through the glyph list it
belongs to. Attribution is by the **tightest base that still covers the run's tiles**, because a screen picks its base
to sit right under its own tiles; without that rule the encyclopedia's kana runs are also claimed by the items list
(whose window overlaps) and the translated items page reports as 117 untranslated runs.

Measured on the beta19 build: **22 glyph lists** (the pipeline owns 10 screen specs), 239 referenced runs, and **121 of
them still read as Japanese** (two or more kana in a row). `--selftest` asserts the census reproduces the shipped items
labels (`NONE` / `SUIT` / `BDG` / `ACCESS` / `MED` / `GOODS` / `MEAL` / `ITM`), which is how the tool's own 3-byte-prefix
bug was caught: every label came out three slots late.

**Seven screens are byte-identical to the Japan dump and own Japanese runs** - the pipeline has never written to them,
which is the strongest possible statement that they are untranslated:

| glyph list | screen | runs still Japanese |
|---|---|---|
| `0x1210F` base `0x72` | **shop** | `かう` `うる` `へらす` `ふやす` `なにもありません` `たべもの` `くすり` `どうぐ` |
| `0x12D72` base `0x30` | **Druaga floor banner** | `フロア` `なにもありません` |
| `0x12B95` base `0x92` | order / possession panel | `しょじ` `オーダメイド` |
| `0x12607` base `0x8D` | form/stats panel | `(女の子せんよう)` `(男の子せんよう)` `特技のかず` |
| `0x12701` base `0xB2` | item/label panel | `あてなにも` `くださつマ` ... |
| `0x12943` base `0xA8` | attack/move panel | `へんし` `げきりしやげんレ` |
| `0x12440` base `0xD0` | misc panel | `まとNO,れ` |

The shop is the user-visible one: `かう` / `うる` / `へらす` / `ふやす` is its whole action row. **Nothing in
`script/menu.py` covers any of these lists**, and `docs/status.md` never listed them, because no tool had ever
enumerated them - the beta reports only ever surfaced the Japanese a player happened to walk into.

Two limits of the census, measured rather than assumed:

- **It is a static inventory, not proof of what is on screen.** A run can keep a stale pointer after a screen was
  re-pointed at a relocated copy (`特技のかず` above is suspected of exactly this: the change menu now reads `0x7C45`), so
  the last step for each screen is still the draw-site hook at bank 4 `0x52FE`, or one screenshot;
- **widening it past bank 4 does not work yet.** Banks 9, 13 and 14 hold single bytes that coincide with `LD HL,imm`
  immediates in ordinary data, so an all-bank scan reports hundreds of "runs" that are not text. Bank 4 is the tier
  that was validated against shipped translations.

## Still unknown

- Which other screens use which tables - the census above now enumerates them (22 lists); what is missing is the
  *draw-site* association, i.e. which runs a given screen actually draws, for the screens that share bank 4's run area.
  The pause menu has the status tab (above), a skills tab, an equipment tab, an items tab, a party tab, a tactics tab,
  the status-detail and personality sub-screens, the yes/no prompt, and the battle command panel.
- How a screen is *selected* (which bytecode routine owns which table). The safest method found so far is to search
  the ROM for the frame row, or for the run pattern, and then A/B test.
- The `0x14` header on each frame record and the exact meaning of a run count; both were treated as opaque and
  preserved.
