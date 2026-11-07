# Watchpoint harness (libmgba)

`tools/gbdbg/mgbawatch.c` is a headless libmgba runner with a **write/read watchpoint**. It complements PyBoy
(input/screens, no watchpoints) and gbdbg (watchpoints, but currently stuck at boot on this ROM).

## Build

```sh
bash tools/gbdbg/build_mgbawatch.sh
# -> $HOME/mgba/mgbawatch
```

It needs the mGBA source tree (`~/mgba/mGBA-src`) and a `libmgba` built with debuggers
(`USE_DEBUGGERS=ON`); the existing `~/mgba/build` has that.

## Use

```sh
LD_LIBRARY_PATH=$HOME/mgba/build \
SAVE=build/topnd_en_beta11.sav \
WATCH=0xC693 WATCH_NEW=11 WATCH_LIMIT=4 \
$HOME/mgba/mgbawatch build/topnd_en_beta11.gbc 1200 /tmp/out \
  305:309:START 340:344:DOWN 360:364:A ...
```

- `STATE=path` loads a raw `0x11800` mGBA GB state instead of (or after) the save.
- `WATCH=HEXADDR`, `WATCH_TYPE=write|read|rw`, `WATCH_NEW=HEX` (only count writes with that new value),
  `WATCH_LIMIT=N`.
- Key schedule: `first:last:KEY`, one per argument; `PULSE=1` releases on odd frames.
- On a hit it prints PC, ROM bank (state offset `0x168`), WRAM bank (`0x16A`), SP/HL/BC/DE/AF and the top
  stack words, writes `PREFIX_hitN.png`, then continues.
- `STATE_DUMP=1 STATE_EVERY=N` writes raw states like `mgbarun`.

## What it already found

- OAM shadow buffer base **`0xC600`**; the status face attributes are **`0xC693/97/9B/9F`**.
- The **OAM writer** is bank 6 **`0x4D30`** (a generic sprite writer: x, y, tile, attribute from
  `DE/BC`; the face attribute is `B`). A pause-face write is `B=0x10`; the HUNT status icon is the
  `B=0x11` variant, which was not reached by the current boot route.
- The clear loop at bank 6 `0x4E16` fills `0xC600..0xC69F` with zero; ignore its watch hits with
  `WATCH_NEW` or the zero-write filter built into the callback.

## Page/font finding (2026-...)

The MARTEL page loader reads **bank 3 `0x6048` as a page-encoded text stream**, not a normal dialogue string:

- JP: `50 07 20 bd ba bc 11 b9 ...` (page codes, `00` terminators).
- EN: `45 41 4c 20 ...` ("EAL SOME HP!"), ordinary ASCII.
- The page bank/pointer/font at bank `0x26` `0x58FC` are identical; `CCD7=8` in both.

So the translation replaced page-encoded data with normal text; the page loader's `0x24CA` loop is the symptom.
The decoder at `0x24B3` treats each byte as a **bitfield** (four `RLCA` tests, then a low-3-bit `RST 00` jump table at
`0x24D0`). `0x24CA: JR C,24CA` is the **invalid/hang** command: bit 3 set with bits 7..4 clear. The JP program bytes
avoid that pattern; ASCII like `0x45`/`0x41` hit it. This is a compressed page program, not a plain glyph string.

The fix is **encode English into the page program** (derive the opcodes from the JP program and the font page) or
**reroute** the event to the normal dialogue renderer; not a pointer/loop patch.

### Decoder handlers (bank 0)

| command | condition | behavior |
|---|---|---|
| `0x2658` | bit 7 = 0 | if `C<8`: 2-byte operand, table `0x56D9`; else 3-byte table `0x56DF`, `CALL 0x4F4D`, `CALL 0x500F` |
| `0x261D` | bit 6 = 0 | `C&0x3F`: if zero copy `CCE1` 3 bytes, else `CALL 0x5189` |
| `0x25BD` | bit 5 = 0 | `C&0x18` selects 0/1/2/3 operand bytes; `CALL 0x500F` |
| `0x2607` | bit 4 = 0 | 1 operand byte; `CALL 0x5039` |
| `0x24CA` | bit 3 = 1 and bits 7..4 = 0 | invalid-command self-loop |

The page font/pointer is `CCD5/CCD6 = 0x58FC`, bank **0x26**; the text/program pointer is `CCDB/CCDC`.

### The page font and the girl-face font are the same page

The `0x8240` font page is the page the face sprite uses **and** the page renderer's font page. Beta11's face hook
rewrites `0x8240`; the MARTEL hang moved from `0x24CA` (beta10) to `0xC6AA` (beta11). That is the shared root:
fixing the small face by changing `0x8240` also changes the page font. The correct order is:

1. put the correct face in a **separate** tile set (`0x8300`, tile `0x30`) and point the small face OAM at it;
2. leave `0x8240` as the original page font;
3. then encode/reroute the page text.

The name screen already uses the correct face at `0x30`, so the tile set exists.

### The page font is compressed, not 2bpp tiles

Rendering bank `0x26` `0x58FC` as ordinary 2bpp 8x8 tiles produces noise, not glyphs (saved as `work/shots/pagefont.png`). The page font and the page program at bank 3 `0x6048` are a compressed pair produced by the page renderer, not a normal font sheet. So a normal-font swap alone cannot fix the page; it needs either a page-program encoder for the English text or a reroute of the event to the normal dialogue renderer.

A quick reroute test failed: patching the generic page loader at bank 5 `0x507C` to set bank 3 and `CALL 0x123F` with the text pointer `DE` returned to the house, not the altar. The loader is shared by other pages; the reroute must be at the altar's call site, not the loader.

The altar starter is bank 7 file `0x1C037`: it loads `CCD5/CCD6`, sets `A=3`, and uses the far-call helper `0x04F7` with inline address `0x507C`. A targeted reroute there (set bank 3, `DE=0x6048`, `CALL 0x123F`, `RET`) white-screens at WRAM `0xE548`. The normal text engine needs the text-box/display-list setup the page screen does not have, so a reroute is not a short patch either. A plain `RET` at the altar starter also returns to the room, not the altar; the starter is essential to the event, so skipping the page aborts it.

### The page compiler

The page decoder builds a **display list**, not text: `0x500F`/`0x5039` append 5-byte records (`C`, `B`, `E`, `0`, `0`) at `CCDD/CCDE`; `0x4F4D` adds a record offset. The tables `0x56D9`/`0x56DF` are 3-byte **code -> routine** entries (`0x5886`, `0x588F`, `0x65C4`, `0x58EB`, `0x5916`, ...). The page font at `0x58FC` is the glyph bank those routines read. So the page program is a custom display-list program plus a custom compressed font. English needs a new page font/program or a full page-image replacement - not a text edit, pointer, skip, or reroute.

**The beta9 ss3 lock is the Narikiri House/inn screen, not Martel.** Rendering `ss3.state` shows the inn room with a Y/N prompt and a corrupted bottom text box; WRAM contains `NARIHSE`, `PARNT`, `KLUE`; `CCE7=2` (the page is complete), and PC `D682` is in the font/name buffer. So the game-locking glitch is a **house/inn text-box/display-list** lock, likely a buffer/name-insert overflow, separate from the Martel page loop. Re-focus the lock work on the inn dialogue.

**Confirmed shared root:** reverting the beta11 face hook (restore `0x06E4`, zero `0x3F40`) returns Martel to the beta10 failure exactly: PC `0x24CA`, `HL=0x6048`, `CCE7=0`. With the face hook the same route reaches `0xC6AA`. So the face page and the page decoder are the same font page; the proper face fix must use a separate tile set (`0x8300`/`0x30`), not the page font at `0x8240`.

**Page data overlap:** the page pointer is bank `0x26` `0x58FC`; the page text is bank 3 `0x6048`. The normal spell string starts at file `0xE045` (bank 3 `0x6045`), so the page compiler reads **3 bytes into** the spell string (`31 20 48` = `1 H`, then `50 07 20 ...` JP / `45 41 4c ...` EN). The JP bytes at `0x6048` are page-encoded; the English build has normal ASCII. Replacing the two `0x0A` bytes with `0x00` did **not** fix the page loop, even without the face hook. At the `0x24CA` loop the invalid byte is `A=0xBF` from the page table/font (`0x56DF`/`0x58FC`), not from the text. Next: map the `0x56DF` entries for the ASCII letters and the page font glyphs.

**ASCII glyph table (bank 5 `0x56DF`):** entries are 3 bytes (`advance`, `address`). Examples: `A` (`0x41`) -> `02 89 6B` = `0x6B89`, a real glyph script; `L` (`0x4C`) -> `00 11 6D`; `E` (`0x45`) -> `01 EC 69` = `0x69EC`, which is a **stub**: `XOR A; LD C,A; LD B,A; LD E,A; RET`. The page font/table has real scripts for some ASCII letters and stubs for others; the English spell page uses letters that are stubs (including E), so it cannot draw them. Scanning `A`-`Z`: only **D** and **E** are the `AF 4F 47 5F C9` stub; every other letter has a real script. Patching the D/E table entries to the A script (`02 89 6B`) did **not** fix the loop; the A script needs the actual glyph source/record, so copying it is not enough. The next font step is to add real D/E glyph scripts or point them at copied normal-font glyphs. The glyph source table is at bank 2 `0x4051`: A -> `0xC9BB`, B -> `0xCA17`, C -> `0xCA73`, D -> `0xC6E5`, E -> `0x6FDF`. The page font glyphs live in WRAM; the E source `0x6FDF` is not a valid WRAM glyph (it is ROM/code), which matches the E stub. Repointing D/E sources to A's `0xC9BB` and adding a D/E script still left the `0x24CA` loop. The page compiler's display list is at WRAM `0xCBDF`; at the lock its first record is `00 4b 00 00 fc`, and the executor's `A=0xBF` comes from the page font, not the text.

**The `0x4051` table is party names, not glyphs:** `0xC9BB` = `DIO`, `0xCA17` = `MEL`, `0xCA73` = `KLUE`. The `0x56DF` entries for A/B/C are **name-insert** scripts, and D/E are stubs; the other ASCII entries are page commands, not a normal letter font. The English spell page at bank3 `0x6048` is normal text; the page compiler expects a **command stream**. So adding D/E glyphs is the wrong direction: the page needs an **encoder** for its command format, derived from the JP page text and the visible JP page.

**Line-wrap patch is a second fault:** the `0x140AF`/`0x140AB` code patches (16 -> 17 columns) make a step build lock at `0xC6AA`; without them a step build reaches `CCE7=2`. But the current full build with `WRAP18=False` (no code patches) **still** locks at `0xC6AA`, so the wrap patch is a contributing fault, not the sole root. The page trigger in the step build may also differ; and the page command/data fault remains. The font project needs English glyph scripts/glyphs for the stub letters, copied from the normal font or drawn into the page font. The glyph scripts are data/code using `0x04F7` inline far-calls and the page buffer at `CCDF`.

**The page text is the spell list:** bank 3 `0x6048` is exactly 3 bytes into the string at file `0xE045` (`1 HEAL SOME HP.`). The `00E045` translation record and the page text are the same ROM bytes. The JP bytes at `0x6048` are page-encoded spell-list data; the English translation wrote normal ASCII over the same bytes, and the page compiler reads the translated spell list. The correct framing is therefore a **spell-list page encoder**, or keeping the page data separate from the normal string translation.

**The lock is not the page loader for ss3.** The beta9 lock state `ss3.state` dumps as PC `D682`, SP `C0FF`, bank 6, stack `0046 2401 009A`; D682 is WRAM data (`ED`, illegal opcode), not the page loop. A custom handler installed at the bank 5 page loader `0x507C` was not reached; the 0xC6AA/D682 jump happens before the page loader. The page/font corruption is producing a bad jump into WRAM data, so the next target is the jump source, not the page compiler entry.

**OAM mapping (PyBoy, beta11):**

| screen | OAM 36..39 tiles | flags |
|---|---|---|
| pause | `0x04,0x05,0x06,0x07` | `0x10` (palette 0) |
| status | `0x24,0x25,0x26,0x27` | `0x11` (palette 1) |

The pause face is already palette 0 and is not the page-font tile. The **status HUNT icon is tile 0x24 on the page
font page**: that is why the face fix and the page font are coupled. The separate-tile fix is to write the face to
`0x8300` (tile `0x30`) and point OAM 36..39 at `0x30..0x33` with palette 0; then leave `0x8240` alone.
The generic writer is bank 6 `0x4D30` (`B`=attribute, `C`=tile). The status-page route in mGBA from the battery
save does not redraw after load, so the tile writer was not caught. A PyBoy ROM logger/halt at the generic writer's
tile store (`0x4D2C`, filtered to `A=0x24, B=0x11`) also did not trigger on the status route, so the status OAM is
not built through that generic writer; it has its own builder. Next: find the status-page OAM builder in the bank 11
menu code (or catch it with a state before the status setup).

## Next targets

- `0xC693` with `WATCH_NEW=11` on a route that reaches the status page, to get the `B=0x11` caller.
- The page encoder: compare the JP page stream at bank 3 `0x6048` with the page font at bank `0x26` `0x58FC`;
  identify the code/glyph/length/end bytes and encode the English page.
- The MARTEL page end: `0xCCE7` and `0xFFD4`, plus the page decoder `0x24B3`; watch `CCE7` for the value `2`
  and compare JP/EN.

## Route/timing caveat (2026-...)

A `settle`-based title-menu route started NEW GAME, not CONTINUE SAVE; the explicit DOWN + LOAD DATA prompt also failed to load in one run. A fixed save load (`start,a,a,a` with waits) does load the house (PC `0x1E61`), but following it with `settle` on the room crashes at `0xFED5`, because `nd.text_tiles` cannot distinguish a dialogue box from a map (see the warning in `nd.py`). The page has not yet been tested with a reliable, save-loaded route; the fixed-wait page lock may be partly route timing, and the English page command data still needs verification.

**Page trigger is the altar `up/up`, not the `A`:** saving a fresh PyBoy state immediately after the two `up` presses gives PC `0xC6AA`, `CCE7=0` in the English build - the state is already locked before any `A`. The JP build at the same point is `0x1EA6`, `CCE7=0`, with no page. The page/command data fault is at the altar transition, and the `A` tests were after the lock. The **screen at that state is still the altar room**, even though PC is `0xC6AA` - so the `up/up` transition jumps into WRAM **before** any page is visibly drawn. The immediate target is therefore the altar event script/text at the `up/up`, not the page compiler entry; the page compiler/font conclusion only applies if/when the page is actually entered. **Timing changes the lock address:** the fast route (`hold=30, wait=350`) gives `0xC6AA`; the slow route (`hold=20, wait=700`) gives `0xE8CB`. Both are WRAM/data jumps with `CCE7=0`, and neither shows a page. The altar event/text path, not the page compiler, is the current blocker. At the fast-route lock the stack is `22 05 0D 93 48 D3 46 00 ...` with `SP=0xC0F9`, `HL=0xC67C`, `PC=0xC6AA`: the top `0x0522` is the far-call helper, then `0x930D` and `0xD348` in WRAM. The next trace target is that altar event-script/far-call path.
