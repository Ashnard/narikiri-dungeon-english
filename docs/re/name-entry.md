# The name-entry screen (kana in, kana out)

The screen was turned into a Latin keyboard by relocating its glyph list to `0x13B40` (base tile 0xB0) and repointing
the upload at `0x230DC` from `0x5F88` to `0x7B40`. The **keys** render letters, but a key press still stores the
original **kana code**, so the typed name shows kana and is saved as kana. This file records what is known so the next
session does not re-derive it.

## Measured (PyBoy, beta4)

| key | stored code | glyph | key | stored code | glyph |
|---|---|---|---|---|---|
| A | `0x88` | ナ | F (one row down) | `0x72` | ッ |
| B | `0x89` | ニ | K (two rows down) | `0x6A` | ヲ |
| C | `0x8A` | ヌ | P (three rows down) | `0xA5` | を? |
| D | `0x8B` | ネ | | | |
| E | `0x8C` | ノ | | | |

Within a row the codes are consecutive, so each key maps to a byte of a code list. The buffer is `0xD6F1`, the field
draws `font(code)`, and `B` deletes (a name deleted to empty returns to the default, `ML` for the girl).

**Ruled out** as the source of the stored code: the relocated Latin list (`0x13B40`), the `20 01 47` list at `0x11F88`,
and the two `LD (0xD6F1),A` sites (`0x1079C`, `0x14E8A`) - hooking every `EA F1 D6` in the ROM fired on none of them
while keys were typed, so the append happens through `LD (HL),A`.

## Where the code comes from (found)

`tools/research/gbdis.py ROM 0x2336e 120` - the key handler, bank 8:

```
02336E  F0 B7        LDH A,(FFB7)       ; button state
023384  FA 8D D4     LD A,(D48D)        ; row selector
023387  CD F7 04     CALL far(51ED, 0A)
02338D  7B           LD A,E             ; A = 5*E + D  (key index inside a run)
023393  FA 21 D7     LD A,(D721)        ; run/group selector
023397  C6 4C        ADD A,0x4C         ;   ... group pointer table at cpu 0x794C (bank 8)
023399  6F ...       LD L,A / LD H,0x79
02339F  2A 66 6F     LD A,(HL+) / LD H,(HL) / LD L,A   ; -> row-pointer list
0233A2  ...          HL += 2*D48D                          ; -> this row's 5 codes
0233B1  09 7E        ADD HL,BC / LD A,(HL)                 ; THE CODE
0233B4  FE 03        CP 3                                  ; codes < 3 ignored
0233D0  71           LD (HL),C                             ; append to 0xD6F1 + length
```

Walking the chain (`work/run2/walk_codes.py`) gives the real kana rows, e.g. group 0 has `0x796D: あいうえお`,
`0x7986: はひふへほ`, `0x799F: っゃゅょ`; group 1 has `0x79B4: アイウエオ`, `0x79CD: ハヒフヘホ`, `0x79E6: ッャュョ`.

**Not yet resolved:** the measured codes (ナニヌネノ for A..E) are *not* in those lists, so the visible keyboard reads a
different row set than `D721 = 0/1` - either `D721` is switched at runtime (the init writes 1), or the grids for the
two visible columns come from another table. That mapping is the one remaining step; after it, the fix is a **data patch**:
overwrite each row's 5 code bytes with the ASCII codes of the letters our glyph list shows at those positions, in the
same order. No code change and no relocation needed.

## How to test a candidate quickly

```
python -X utf8 work/run2/nameprobe2.py - build/topnd_en_beta4.gbc          # reach the screen, press one key, print the code
python -X utf8 work/run2/nameprobe3.py                                    # one boot, several keys (B deletes between presses)
```

Both drive PyBoy to `GIRL NAME?` (START, UP, A, then A presses until row 1 reads NAME) and read `0xD6F1`.

## Resolution (same session): the key codes are patched

The indirection was found by hooking the fetch itself: with PyBoy's `hook_register` on **bank 8, cpu 0x73B2** (the
`LD A,(HL)` that reads the code), the callback's `register_file.HL` names the exact ROM byte each key stores.
Pressing keys on the unmodified build gave:

```
key A -> HL=79C8 code=88 ナ      key C -> HL=79CA code=8A ヌ
key B -> HL=79C9 code=89 ニ      one row down -> HL=79E1 code=9F ワ (the Z key)
```

`0x79C8` in bank 8 is file **`0x239C8`**, and the five bytes there (`88 89 8A 8B 8C`) are the A-E row. Every row of the
grid is five consecutive bytes like that, and the whole list exists **twice**, `0x91` apart (`0x239C8` and
`0x23A59`) - the game's two kana copies. Ten rows x two copies = 20 writes, all in `script/menu.py` as
`_NAME_KEY_ROWS` (appended to `BYTES`), so `menu_patch` validates the old kana against the Japan dump like every other
edit.

Verified on screen with the rebuilt ROM (`docs/screenshots/37_name_entry_ascii.png`): typing A B C puts `41 42 43` in the
buffer at `0xD6F1` and the field reads `ABC`, and the keys still render their Latin letters. `check.py` gained
"name-entry keys store ASCII", which reads all 20 rows back out of the build and fails if any is still kana.

**The rows are, in keyboard order** (kana -> ASCII): ナニヌネノ -> A-E, アイウエオ -> F-J, カキクケコ -> K-O,
サシスセソ -> P-T, たちつてと -> U-Y, ワ≡ンー -> Z0123, ハヒフヘホ -> 45678, マミムメモ -> `9 , . !`,
ヤ ユ ヨ -> `? - : / (`, らりるれろ -> `)` + blanks.

## Still open on this screen: the DONE confirmation

Pressing DONE now reproduces the player's second report (`work/play/done_after.png`): the keyboard area turns into black
blocks with stray fragments, and only `N Y` and `DONE` stay readable. The tile map is *unchanged* at that moment (the
keyboard's tiles are still in the map, rows 7..15), so the tiles themselves have been overwritten - the dialog uploads a
glyph list over the range the keyboard uses. The next step is the control experiment: drive the **Japan** ROM to the same
prompt and compare, which says whether the dialog is ours to fix or the original's behaviour.


## The "weird tiles" are the MODE page, not a dialog

Pressing four times down + A does **not** reach DONE - it lands on **MODE**, which switches the keyboard to its second
page. That page's map uses the same tile base (**0x67**) but nothing uploads glyphs to it any more: our Latin list is
uploaded once, to base 0xB0, and in the original game page 1's kana upload is what page 2 reuses. So page 2 renders stale
tiles - the black blocks the player saw (`work/play/done_beta4.png`).

Evidence:

- decoding page 2's cells through the **original** list (`20 01 47` at file `0x11F88`) gives the kana keyboard back
  (`あうおかきくけこ / さしすせそ / たちつてと / なにぬねの`, plus `トミマニ` where our DONE label would be) - so the cells
  are the kana layout, drawn from a list whose tiles are not there;
- with the list moved back to base 0x67 (scratch ROM `work/play/base67.gbc`) the blocks become **letters** - page 2
  renders whatever page 1 uploaded, confirming there is only one upload;
- the same state renders identically on **beta3** and on the Japan ROM, so this is not a regression from the input fix.

**RESOLVED (D18): both pages now draw the same Latin keyboard.** The list went back to base tile 0x67 with **119
slots** - page 2's letters at tiles 0x67..0x92, blanks for its small-kana column at 0x93..0xAF, page 1's letters
unchanged at 0xB0..0xDD - so the one upload fills both halves again. Three page-2 cells had borrowed their glyphs from the
shared UI list (tiles F9/F8/FA = い/は/え, which the yes/no patch turned into blank/Y/N) and were re-pointed at this
list's own B/D/Z tiles; the '.' cell was a 0x00 placeholder and now has the space and period tiles; and the MODE page's
own label (カタカナ, four tiles 9F A0 9F A1 - a word that repeats a tile and so cannot spell MODE) now points at page 1's
label tiles, so the button that returns to page 1 stays visible (`docs/screenshots/41_name_entry_mode_page.png`).

**The key codes needed the same treatment, and were wrong before this.** The handler indexes its code rows by
(column, row) with the block list chosen by a group byte at `0xD721` (**1** on page 1, **0** on the MODE page), and
each page has its own ten rows, stored twice 0x91 apart:

| page | rows |
|---|---|
| 1 (default, katakana) | `0x239B4`-`0x239C8` (left column), `0x239CD`-`0x239E1` (right) |
| 2 (MODE, hiragana) | `0x2396D`-`0x23981` (left), `0x23986`-`0x2399A` (right) |

The beta5 table patched page 1's rows **one row out of step** (the `U V W X Y` row typed タチツテト, the `)` key typed
ラリルレロ) and spent two patches on page 2's rows instead, so the MODE page typed kana. All twenty rows are now patched
from the display order, confirmed by matching every display glyph against the code rows in the Japan dump. Verified by
pressing keys on both pages: the name buffer receives the same ASCII on each (`MLCU`).

The old page-2 glyph-list investigation is resolved: D18 moved the shared Latin list back to tile base `0x67` with
119 slots, so both the default and MODE pages draw the same keyboard from one upload. The two copies of the key-code
rows are patched at `0x91` spacing, and each page stores the ASCII/glyph code that its displayed key promises.

### Runtime punctuation verification (2026-11-16)

The punctuation keys are now checked through the live PyBoy keyboard, not only by reading the ROM table. Run
`tools/research/progress_vwf_name.py` to create `work/vwf/name_keyboard.state`, then run
`tools/research/verify_vwf_name_punctuation.py`. The verifier presses comma, period, exclamation, question mark,
hyphen, colon, slash, both parentheses, and space; each byte appears in the name buffer as expected. Period uses the
game's special `0xA1` code. The route then submits `MEL.` and confirms that `0xA1` reaches the dynamic child-name text
through VWF, with visible dialogue ink and no crash. Current ROM SHA-1: `a4ee4f42a103788ba6d08b1f689f5ff205325409`.

