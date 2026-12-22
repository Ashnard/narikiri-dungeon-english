# Debugging the GB core (what works, what does not)

The renderer work needs a debugger. PyBoy gives one PC sample per frame and no watchpoints, so this was the project's
wall for many rounds. mGBA 0.10 does have scripting, and two builds are now in the workspace
(`mGBA-0.10.5-win32/`, `mGBA-0.10.5-ubuntu64-oracular.tar.xz`). Both contain Lua 5.4.7 statically linked.

## Headless libmgba: reading the user's own savestates (round 38)

mGBA's Qt debugger opens a window, so the user's savestates and recordings were unusable. They can be read without a
window: build libmgba from source and drive it from a small C harness.

```
git clone --depth 1 --branch 0.10.5 https://github.com/mgba-emu/mgba.git ~/mgba/mGBA-src
cmake ~/mgba/mGBA-src -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBUILD_QT=OFF -DBUILD_SDL=OFF \
      -DUSE_FFMPEG=OFF -DUSE_LUA=OFF -DUSE_ELF=OFF ...
cmake --build . --target mgba
```

The prebuilt `.deb` from the release tarball **cannot be used**: it links `libavcodec.so.61` and `lua5.4`, which this
release does not provide, so it cannot even be dlopen'd. Building the core with ffmpeg/lua/elf disabled avoids that.

`tools/gbdbg/mgbarun.c` loads a ROM, loads a raw `0x11800` GB savestate, presses keys, runs frames and writes PNGs via
`mCoreTakeScreenshotVF` (and, with `STATE_DUMP=1`, the raw state beside each PNG - see round 39 at the end). Four bugs, each found by backtrace rather than guesswork:

| symptom | cause | fix |
|---|---|---|
| video 256x224, then segfault | `mCoreFind` picked the **GBA** core | use `GBCoreCreate()` |
| segfault inside `_GBCoreReset` | core config never initialised (`mCoreConfigGetIntValue` on a null hash table) | `mCoreInitConfig()` before `init` |
| frames byte-identical across two different ROMs | my own `setVideoBuffer` buffer is not what the core renders into | let the core take its own screenshot |
| "Savestate is for a different version of the game" | the state belongs to the ROM it was recorded with | load the matching ROM (`work/topnd_en_final.gbc` for the older movies) |

Also: run a couple of frames **before** `core->loadState`, or the core stays frozen (LY pinned, nothing advances).

### What a .mvl actually is

`.mvl` is mGBA's **video log**, not an input movie: `mVL\0` magic, a header (frame count at `0x14`), a
`mVL_BLOCK_INITIAL_STATE` block holding a full `0x11800` savestate, then zlib chunks of *video dirty-writes*
(VRAM/palette/register/OAM records carrying a `0xDEADBEEF` marker). It records the **screen**, so there are no keypresses
in it to replay.

Consequences:
- The embedded savestate loads and renders fine: `debug2` starts on the title screen, `debug3` at the namco logo.
- Watching a log end-to-end needs `mVideoLogCoreFind` + `mVideoLogContext*`; wiring it up as a core makes `runFrame` hang.
  A savestate taken just *before* the moment of interest is far more useful than a log.

## The renderer model is now known: glyphs are composed into their own tiles

Reaching the actual dialogue in the headless harness settled what the renderer does, and it is better news than
expected. At the prologue, the `0x9800` map reads:

```
TM 9800 14 0E00 E0E1E2E3E4E5E6E7E8E9EAEBECEDEEEF 000E
TM 9800 16 0E00 F0F1F2F3F4F5F6F7F8F9FA0000000000 0E
```

The tiles are **sequential**, which rules out `tile = code + 0x9F`. Dumping the tile bitmaps proves why:

| tile | bitmap | letter |
|---|---|---|
| E0 | `..###...` / `.#...#..` / `##......` | **C** |
| E1 | `.##...#.` / `.###...#` / `.######.` | **H** |
| E2 | `.####...` / `..##....` | **I** |
| E3 | `####....` / `.##.....` | **L** |
| E4 | `#####...` / `..#..#..` | **D** |

"CHILDREN" is C,H,I,L,D,R,E,N at tiles `E0`-`E7`, and "PARENT" continues at `F0`-`FA`. So the engine
**composes each glyph into its own VRAM tile slot, in map order, and writes that slot index into the map**. It is not a
font cache (the two `R`s in the two lines occupy different tiles).

This matters a lot for the objective: a narrower advance does not require inventing a glyph compositor, because one is
already running. It requires changing how many columns a glyph consumes in that composition, and the tile slots it hands
out. The 4px target (two glyphs per tile) is a change to this composition step, not a new renderer.

### Getting there in the harness

The ROM does boot in binjgb; earlier "white screen, all-zero maps" was simply the intro phase. Reaching the dialogue
needs `frames 600` then about 400 alternating `press a` / `press start` with ~20 frames between. `save` at that point
gives `work/shots/text.state`, so later experiments `load` it instead of replaying ~10k frames.

Two dead ends worth recording, so they are not repeated:
- `watch 99C2` reported a `nop` as the writer and the byte oscillating `E0<->FF`. `emulator_read_u8_raw` goes through
  `read_u8_pair(..., TRUE)` and returns `INVALID_READ_BYTE` (0xFF) while the PPU owns VRAM, so a raw read of the tile
  map mid-frame is meaningless. Use `emulator_get_tile_map()` / `emulator_get_tile_data()` for VRAM, or watch WRAM.
- `watch C705` (the column counter) saw no write, because the saved state sits at a **finished page** and the injected
  A presses only completed the last glyph (the `。` appeared between screenshots) rather than starting a new page. Input
  itself is proven working: before/after screenshots differ.

Next step: catch the glyph-composition routine by watching the **tile data** it writes, which needs a VRAM read that
does not go through the PPU-blocked path (compare `emulator_get_tile_data()` snapshots, or watch the tile-map array).

## The renderer is a display list (round 28)

Watching `0x99C2` for a **glyph** write, with the harness driving its own input (`watchm ... auto e0` alternates A and
START each iteration), caught it and produced the call chain:

```
WATCHM change frame=67 00>E0
HITM pc=4D24 bank=01 00>E0  [01]0x4d24: 12  ld [de],a   (step 52237)
BT [00] stack=C0E9 -> 4D10 : [01]0x4d0d: cd 1f 4d  call $4d1f
BT [01] stack=C0EB -> 4326 : [01]0x4323: cd 6c 4c  call $4c6c
```

The pieces, all in bank 1 (except the builder in bank 0):

- **`0x4D1F` — write one map cell.** It consumes a 3-byte record from `(HL)`:
  ```
  4D1F  2a  ld a,[hl+]     ; destination low
  4D20  5f  ld e,a
  4D21  2a  ld a,[hl+]     ; destination high
  4D22  57  ld d,a
  4D23  2a  ld a,[hl+]     ; tile index
  4D24  12  ld [de],a
  4D25  c9  ret
  ```
- **`0x4D0A` — the caller**: `call 0x15f8` (build/advance), `call 0x4d1f` (flush one cell), then `ld de,0xc748` and
  `ld [de],a` / `inc de` — i.e. it stores the updated stream pointer (L, H) into **`0xC748`**, the very pointer that was
  identified long before as the text engine's stream pointer.
- **`0x15F8` — a display-list `memcpy`**: reads a 4-byte header (dest lo, dest hi, count, source page) then copies bytes
  from `(HL)` to `(DE)`. So the engine builds a list of blit commands and executes them, which is why glyphs end up in
  their own tile slots and why the map holds sequential indices.

### Where this leaves the VWF patch

The map cell write is understood, but it is only the tail of the pipeline. The tile index in that 3-byte record is
computed **earlier**, by whatever builds the display list - that is where a column advance lives, and therefore where a
4px or 5px advance must be introduced. Static search for the base constant did not pin it down: `ADD A,0xE0` at
`bank1:0x400E` is a **false positive** (`3E C6` is `LD A,0xC6` at `0x400D` and `E0 46` is `LDH (0x46),A`), and the other
hits are in unrelated banks. Next: trace the record builder by watching the 3-byte record as it is produced (the stream
pointer at `0xC748` is known, so watch the bytes just past it), or break on `0x4D1F` and inspect `HL`/`DE` on entry.

### SOLVED: the glyph copy source is the font itself, bank 0x2A

Single-stepping the copy settles it. The executor switches bank first:

```
15F8  3e 2a     ld a,42
15FA  ea 00 21  ld [0x2100],a   ; switch ROM bank to 0x2A   <-- the missing piece
15FD  2a        ld a,[hl+]      ; dest lo = 0x00
15FF  2a        ld a,[hl+]      ; dest hi = 0x8E  -> DE = 0x8E00
1601  2a        ld a,[hl+]      ; C = 0x1B
1603  2a        ld a,[hl+]      ; A = 0x5D
1606  69        ld l,c          ; HL = 0x5D1B  (bank 0x2A)
1607  2a / 1608 12 / 1609 1c    ; copy 16 bytes, one per tile byte
```

`0x5D1B` in **bank 0x2A** is file offset `0xA9D1B` = **`0xA990B + 0x41*16`** — the ASCII font glyph for `A`. The copied
bytes (`00 00 78 78 2C 2C 64 64 46 46 FE FE 86 86`) are exactly the `A` pattern recorded in round 1. My earlier guesses
(banks 0, 1, 2, 5) were all wrong because the bank is selected by the display list itself, not by the caller.

So the full per-character pipeline is:

1. **`bank5:4086`** picks the next character; wrap check at `40A2` against `0xC705`.
2. **`bank5:40C1`** emits a display-list command: `copy 16 bytes from font(0xA990B + code*16, bank 0x2A) to tile
   slot (0x8000 + slot*16)`, then `write tile slot to the map cell`.
3. **`bank0:158F`** advances the column (`0xC705`) and the tile slot (`0xC700`, via `bank0:15A5 inc a`).

### The 4px patch, concretely

A 4px glyph is 8 bytes (8 rows x 1 byte) rather than 16 (8 rows x 2 bytes), so **two 4px glyphs are exactly 16 bytes =
one tile**, composed by interleaving the two glyphs row by row. That gives, per character pair:

- one font lookup pair instead of one lookup,
- one 16-byte copy (already the unit the executor handles),
- **one** slot advance for two characters (`bank0:15A5` made conditional),
- both map cells pointing at the same tile.

Required work, in order:
1. Build a 4px font table: 8 bytes per glyph (take the condensed pack's 4px glyphs), for the ~40 characters used,
   = ~320 bytes, placed in free ROM space.
2. Patch the command builder at `bank5:40C1` to emit, for each *pair*, a copy of the two interleaved glyphs.
3. Make `bank0:15A5` advance the slot every second character.
4. Re-flow the corpus to 36 characters per line (2 per 8px tile over 18 tiles).

### Font sizing, measured properly (round 32 correction)

My first measurement of `m3x6` was at the wrong size and made it look unusable. Its **native size is 16**, where it gives:

| size | advance | ink | height |
|---|---|---|---|
| 8 (wrong) | 2.0 | 1-3px | 3-5px |
| **16 (native)** | **4.0** | **3-5px** | **6-7px** |

A 4.0px advance is exactly the 4px slot, and 6-7px height matches the current font, so legibility is preserved. The
two-glyph interleave renders correctly: `work/fontpreview/fourpx.png` shows **"A CHILD HOLDS GREAT PROMISE" - 27
characters on one 160px line**, against 16 today. Some glyphs (M/W) reach 5px ink and are squeezed by 1px in the
composition, which is acceptable.

**So the 4px target is achievable and legible.** The condensed pack remains unusable for 4px (its M/W are 6px wide), and
5px would need a sub-tile blitter; m3x6 at 4px avoids both.

### Implementation plan for 4px (two glyphs per tile)

The display-list executor copies 16 bytes from a source address to a tile, and `ld a,[hl]` can read **WRAM** as easily as
ROM, which makes runtime composition possible without a pair table in ROM:

1. Add an 8-byte-per-glyph 4px font (m3x6 at size 16, truncated to 4px) for the ~40 characters used = ~320 bytes.
2. Add a small routine: given two codes, read both 8-byte glyphs and write the 16 interleaved bytes into a WRAM scratch
   tile.
3. Patch the builder at `bank5:40C1` to, for each **pair**, compose the scratch tile and emit a copy command sourcing it,
   then write **both** map cells with the same slot.
4. Make `bank0:15A5`'s slot advance happen once per pair instead of once per character.
5. Re-flow the corpus to 36 characters per line (18 tiles x 2 glyphs).

### The 4px font table exists and is verified (round 33)

`tools/make_font4.py` builds it and `tools/make_font4.py` + `work/font4/line4px.png` prove it:

- **49 glyphs, 4 bytes each = 196 bytes**, which fits the only free space in bank 0x2A (a 321-byte zero run at bank
  address `0x583A`). Bank 0x2A is mandatory because the display-list executor hard-codes it (`ld a,0x2A; ld [0x2100],a`),
  and 8 bytes per glyph would not fit, so rows are **nibble-packed: two 4px rows per byte**.
- Glyphs come from m3x6 at native size 16 (4.0px advance, 6-7px height). Verified by unpacking straight from the stored
  table: `A`, `C`, `H`, `M`, `W` all read correctly, and composing pairs produces legible text -
  **"A CHILD HOLDS GREAT PROMISE" in 14 tiles** (27 characters) against 16 characters today.

So the font half is done and proven. What remains is purely ROM code, and that is the risk:

1. a composition routine (two packed glyphs -> one 16-byte tile, in WRAM scratch),
2. patching the builder at `bank5:40C1` to emit one copy per **pair** and write both map cells,
3. `bank0:15A5` slot advance once per pair,
4. re-flow to 36 characters per line.

The builder is only **partially decoded**: the command emitted at `bank5:40C1` computes its source from the *slot* value
(`ld a,[0xC700]; add a,0x80; swap a`), which does not match the `0x5D1B` source actually observed at the executor for the
`A` glyph. Until that discrepancy is resolved, patching the builder would be guesswork.

### The builder is fully decoded (round 34)

The discrepancy that blocked round 33 is resolved. Reading B at the computation (`bank5:0x40D5`) shows B holds the
**character code**, and `swap b` turns `0x41` (A) into `0x14`. The source address is then:

```
140D5  cb 30     swap b                 ; 0x41 -> 0x14
140D8  e6 0f     and 0x0F  -> C = 0x04
140DE  c6 0b     add 0x0B  -> 0x1B      ; source low  = (swap(code) & 0xF0) + 0x0B
140E2  ce 59     adc 0x59  -> 0x5D      ; source high = (swap(code) & 0x0F) + 0x59
```

Verified on both characters seen in the stream: `A`(0x41) -> `0x5D1B` = font base + `0x41*16`, and space(0x20) ->
`0x5B0B`, which is exactly the second record observed. So the builder emits, per character:

1. `dest = 0x8000 + slot*16` (from `0xC700`, at `0x140C4`-`0x140D4`),
2. `source = font(0xA990B + code*16)` (from the character code, at `0x140D5`-`0x140E4`),
3. `tile = slot` for the map cell (at `0x140EF`-`0x140F2`).

### Font table injected and verified (round 34)

`tools/inject_font4.py` writes the packed 196-byte table into the only free space in bank 0x2A - the zero run
`0xA983A..0xA990B` (209 bytes, 13 spare) - after refusing if any target byte is non-zero. It writes to
`work/font4/topnd_font4.gbc`, never to the build.

Verified no regression by running the same self-driving glyph watch against the injected ROM: it still reports
`HITM pc=4D24 bank=01 00>E0` at frame 67 with the identical call chain, so the text pipeline is untouched.

### Remaining patch work

1. composition routine: two packed glyphs -> one 16-byte tile in a WRAM scratch, unpacking the nibble pairs,
2. builder patch: emit one copy per **pair** (sourcing the WRAM scratch, which `ld a,[hl]` can read) and write both map
   cells with the same slot,
3. `bank0:15A5`: slot advance once per pair,
4. re-flow to 36 characters per line.

## What the display list contains per character (round 30)

Stopping at the executor `0x15F8` while text is drawn dumps the command stream. Each character produces **two** commands,
7 bytes apart in the stream (observed stride 8):

```
HL=C74B  record: 00 8E 1B 5D C2 99
HL=C753  record: 10 8E 0B 5B C3 99
HL=C75B  record: 20 8E 3B 5D C4 99
HL=C763  record: 30 8E 8B 5D C5 99
```

`0x15F8` decodes a header as: dest = `(byte2)(byte1)`, count = byte3, source pointer = `(byte4)(byte3)`; the unrolled copy
then moves bytes from the source to DE. So command 1 for the first character is "copy to `0x8E00`", the next is "copy to
`0x8E10`", then `0x8E20` - **VRAM tile data, one 16-byte tile per character**, and the following three bytes are the map
write (`C2 99` = cell `0x99C2`, then the tile index).

So the pipeline is confirmed: **one ROM-to-VRAM 16-byte copy per glyph, into a dedicated tile slot, plus a map write**. That
is exactly why every character owns a tile.

### Open question

The **source** of that copy does not decode as a plain 8x8 2bpp tile at any bank tried (0, 1, 2, 5 for addresses
`0x5D1B`, `0x5B0B` - the bytes look like unrelated data, not glyph bitmaps). Either the copy length is not 16, the header
parse is off by a byte, or the source is stored in a different form. This has to be settled before the glyph half of a
4px patch can be written, because composing two glyphs into one tile means controlling exactly this copy.

Concrete next step: stop at `0x15F8` and single-step the copy loop for one command, dumping the source bytes as they are
read and the destination as they land. That removes the guesswork about length, order and bank.

## The text renderer, mapped (round 29)

The complete per-character path is now known. All addresses are CPU addresses; bank 5 is the display-list builder, bank 0
the engine core.

```
bank5:4086   per-character loop (the one found from the wrap code in round 14)
bank5:40A2   wrap check: CP 0xA1 / CP 0xA4, LD C,0x11 or 0x10, compare with (0xC705)
bank5:40C1   build one command:
               3E 03        ld a,3                  ; command id
               FA 00 C7     ld a,[0xC700]           ; TILE SLOT
               C6 80 / CB 37 / E6 F0 ...           ; source address from the slot
bank5:4372   compute destination: reads (0xC705) column and (0xC704) row
bank5:40EB   write dest lo/hi into the command
bank5:40EF   FA 00 C7     ld a,[0xC700]           ; tile index
bank5:40F2   22           ld [hl+],a              ; -> display list
bank5:40FF   21 05 C7 / 34  inc [0xC705]           ; column++
bank5:4103   C3 86 40     jp 0x4086               ; next character

bank0:158F   advance the slot for one placed character:
               21 05 C7     ld hl,0xC705
               34           inc [hl]                ; column++
               21 19 C7 / 34 inc [0xC719]
               21 EA C6     ld hl,0xC6EA            ; DE = queue pointer
               2A 56 5F     ...
               FE EA        cp 0xEA                 ; overflow guard
               30 0C        jr nc, skip
               FA 00 C7     ld a,[0xC700]           ; tile slot
               12           ld [de],a               ; queue the slot
               3C           inc a                   ; <=== THE SLOT ADVANCE, one per character
               EA 00 C7     ld [0xC700],a
```

`bank0:158F` is called from `0x1276 call 0x158F`; the page start `bank5:4065` sets
`0xC700 = (0xC747)`, `0xC705 = 0`, `0xC704 = 0`.

### What this means for the patch

- **One instruction decides the glyph advance: `bank0:15A5  INC A`** (in ROM: `0x15A5`). It increments the tile slot once
  per placed character, which is precisely why every glyph occupies its own tile and why the map holds sequential
  indices. For a **4px advance (two glyphs per tile)** this is the instruction that must become conditional - increment
  only on every second character, e.g. gated on the parity of the column counter at `0xC705`.
- The column counter `0xC705` (incremented at `0x1592` and again at `bank5:4102`) is the wrap input, so the wrap limit
  and the slot advance are separate knobs - good, they can be changed independently.
- **But the slot advance alone is not enough.** Each character's glyph bitmap is written as a full 8x8 tile; for two
  glyphs to share a tile, the glyph-drawing step must place the second glyph in the right half. That routine is the
  remaining unknown, and it is where a 5px (sub-tile) advance would also have to live. So the order of work is: find the
  glyph-bitmap writer, then decide 4px (half-tile, cheap) versus 5px (pixel shift).

## Harness state at round 27

Working and verified: ROM loads and boots, `frames`/`step`/`press` (input proven by differing screenshots), `regs`,
`read`/`write`, `dis`, `tilemap 9800|9c00`, `tiledata FIRST COUNT` (ASCII art of tile bitmaps), `fbstat`, `shot` (PPM),
`save`/`load`, `ticks`, and `watchm ADDR MAXFRAMES KEY MINVAL` - the two-pass tile-map watchpoint that reported the
`0x0653` fill write. `bt` walks the stack for return addresses (mGBA's own backtrace says GB stack tracing is
unsupported, so this is a scan of SP upwards, disassembling the CALL before each plausible return address).

Frame budget is the current tuning problem: `watchm` only presses its KEY once, and reaching the prologue needs
**alternating `press a` and `press start` with ~20 frames between, roughly 200-400 times** (the `deep.sh` recipe).
`frames 600` plus 120 `press a` alone does NOT reach the dialogue - the map stays all zero. So the next watch should
first replay the known-good input sequence, then arm.

Tuning notes that cost time this round:
- Pass 2 must replay the key press as well as the frame count, or it follows a different timeline and the frame number
  means nothing.
- Filtering (MINVAL) has to happen in **pass 1**, not pass 2: the box fill lands hundreds of frames before the glyph, and
  stepping instructions across that gap costs orders of magnitude more than skipping frames does.

## The first VRAM watchpoint hit: 0x0653

With the harness bugs fixed, the two-pass tile-map watch caught a real write from a fresh boot:

```
WATCHM start addr=99C2 value=00
WATCHM change frame=576 00>20
HITM pc=0653 bank=00 00>20  [00]0x0653: 22  ld [hl+],a  (step 12698)
```

The code around it is a **rectangle fill**, not the glyph placement:

```
064F  af        XOR A          ; fill value
0650  0b        DEC BC
0651  04        INC B
0652  0c        INC C
0653  22        LD (HL+),A    ; the watched write
0654  0d        DEC C
0655  20 fc     JR NZ,-4
0657  05        DEC B
0658  20 f9     JR NZ,-7
065A  c9        RET
```

So `0x99C2` first receives `0x20`-ish box fill and only later becomes a glyph tile (`0xE0`). The next target is the
**glyph** write (value >= `0xE0`) and the caller chain that supplies `A` - that is where the per-character column
advance lives, and therefore where a 4px or 5px advance has to be introduced.

Two harness bugs fixed to get here, both worth remembering:

- **`emulator_step` can execute nothing.** It is `emulator_run_until(ticks + 1)`, which computes
  `check_ticks = MIN(until, max_audio_ticks)`. Once the audio buffer is full, `max_audio_ticks` is in the past,
  `check_ticks <= now`, the loop body never runs and it returns `AUDIO_BUFFER_FULL` having executed no instruction. The
  watch loops spun three million times with the emulator frozen. Fix: clear the audio buffer position before each step
  (`step_instruction()`), which is free because we never play audio.
- **VRAM cannot be read mid-frame.** `read_u8_raw` returns `INVALID_READ_BYTE` (0xFF) while the PPU owns VRAM, so a
  raw watch reported a phantom `E0<->FF` oscillation and blamed a `nop`. `watch_map` now snapshots the state, finds the
  frame in which the map byte changes, restores the snapshot, replays to that frame and then steps instruction by
  instruction, reading the map through `emulator_get_tile_map()` (which bypasses the blocked path).

## Headless in WSL: binjgb harness (no windows, no sound)

The mGBA debugger works but is a **GUI window**, which kept appearing over the user's desktop. So the debugger is now a
small C program, `tools/gbdbg/gbdbg.c`, linked against binjgb's core - a plain C library with no SDL and no GUI:

```
git clone --depth 1 https://github.com/binji/binjgb ~/binjgb
cd ~/binjgb && gcc -O2 -I src -I . -o ~/gbdbg <repo>/tools/gbdbg/gbdbg.c \
    src/emulator-debug.c src/memory.c src/common.c src/joypad.c -lm
```

`src/emulator-debug.c` `#include`s `emulator.c`, so that one file plus `memory.c`/`common.c`/`joypad.c` is the whole
emulator. It exposes exactly what was missing: `emulator_get_registers()` (with **PC**), `emulator_read_u8_raw`/
`write_u8_raw`, `emulator_disassemble`, `emulator_get_tile_map`, the framebuffer, and `emulator_step`.

Commands: `frames N`, `step N`, `regs`, `read ADDR LEN`, `write ADDR VAL`, `dis ADDR`, `watch ADDR MAXSTEPS`,
`press NAME`, `tilemap [9800|9c00]`, `fbstat`, `shot PATH`, `save/load PATH`, `ticks`, `quit`.
**`watch` is the point of the tool**: it steps one instruction at a time, compares the watched byte, and prints the PC of
the instruction that changed it - a software watchpoint, which is the capability every earlier attempt lacked.

Verified working: ROM header parsed and checksum OK, `read 0x100` returns `00 C3 50 01` plus the Nintendo logo bytes,
`read 0xFF44` returns a changing LY, `LCDC = 0x91`, ticks advance 97396 -> 194788 -> 292180, and `shot` writes a PPM.

Three bugs worth remembering:
- `Result` is `{OK = 0, ERROR = 1}`, so `if (!file_read(...))` **inverts** the test and rejects a good ROM.
- `init.audio_frequency = 0` crashes the core with **SIGFPE** (it divides by the rate). 44100 is fine and still silent,
  because only binjgb's SDL frontend ever opens an audio device.
- `emulator_read_u8_raw(0x9800)` returns all `FF`, so the first watchpoint was aimed at a bogus address. Use
  `emulator_get_tile_map()` instead of raw bus reads for the maps.

### Current obstacle

The ROM does not reach the prologue under binjgb: after 1000 frames the tile maps (`0x9800` and `0x9C00`) are all zero,
the framebuffer is uniformly white, and the PC keeps sampling inside a delay loop at `0x650`-`0x658`
(`dec c` / `jr nz,-7`), with `BC`/`HL` changing between samples so the CPU *is* executing. `IE` read `0x00` at one
sample. So this is not a harness bug in the "is it running" sense - it is a boot/behaviour difference from PyBoy, which
shows the title and prologue on the same ROM. Next things to try: force CGB mode, check whether the game is waiting on
something binjgb does not raise, or seed a savestate.

`tools/hooks/vwfdbg.lua` + `tools/mgbadbg.py` + `tools/mgba_session.ps1`.

The Lua side is the TCP **client**: it connects out to a Python listener. This matters because mGBA's `socket:accept()`
blocks the emulator thread, which would stall the very stepping we want; connecting out keeps control frame-by-frame.

`mgba_session.ps1` starts mGBA with `-C mute=1 -C volume=0 -C showFps=0`, opens Tools > Scripting, executes
`dofile("<path>")` **in the Scripting prompt line** and then hides both windows. Two things learned the hard way:

- The Scripting window's `QPlainTextEdit` (the editor pane) is **read-only through UI Automation** and keyboard paste
  does not reach it. The `QLineEdit` above it is a **Lua REPL** - it executes whatever you put in it - and it *does*
  accept `ValuePattern.SetValue`. So load the script with `dofile("...")` typed into the prompt, not by pasting code.
- Hiding the window with `ShowWindow(SW_HIDE)` works and the emulator keeps running, which answers the "stop popping up
  in front of me" complaint without needing WSL.

Verified working commands: `ping`, `step N`, `frame N`, `read ADDR LEN`, `key NAME`, `shot PATH`.
`emu:step()` really is one instruction - this is the primitive the project did not have before.

## The debugger console is the real GB debugger

`Tools > Open debugger console…` opens `QGBA::DebuggerConsole`: a `QLineEdit` REPL plus a `QGBA::LogWidget`, and unlike
the scripting API it is wired up for the Game Boy core. Typing nothing and pressing Enter (or `info`) prints real state:

```
A: DF  F: 10  (AF: 0010)      B: 00  C: 68  (BC: 0068)
PC: 5FB8  SP: C0F7            ROM: 0A  RAM: 00  WRAM: 01  VRAM: 00
LCDC: EF  STAT: 81  LY: 90    0A:5FB8:  00  nop
```

Commands that work on GB: `info`/`i`, `dis`/`disasm`, `x/1 x/2 x/4`, `r/1 r/2 r/4`, `w/1 w/2 w/4 w/r`, `break`/`b`,
`watch`, `watch/r`, `watch/w`, `watch/c`, `listw`/`lw`, `listb`/`lb`, `delete`/`d`, `continue`/`c`, `next`/`n`,
`trace`, `frame`, `save`, `load`, `status`, `source`/`.`, `set`, `symbol`, `load-symbols`.

Not supported on GB: **`backtrace`/`bt`** ("Stack tracing is not supported by this platform"), and `frame` takes **no
argument** (`frame 120` is "Wrong number of arguments"; it advances exactly one frame). `readRegister` in the *scripting*
API is also broken for GB (see above) - use the console for registers, the scripting API for memory and stepping.

### Syntax learned the hard way

- Addresses must be **hex-prefixed**: `watch/w 0x99C2` works, `watch/w 99C2` is a parse error, and `watch/w 99C2 1`
  (width) is too. `lw` then lists `1: 0x99C2`.
- `watch 0xADDR` alone is also a parse error; the type suffix is required.

### What a watchpoint actually gives you

A write watchpoint on the first dialogue cell (`0x99C2`) does fire while text draws:

```
Hit watchpoint 1 at 0x000099C2: (new value = 0x00000061, old value = 0x0000000F)
```

but the register dump that follows is **not** the writing instruction - it read `PC: 4859`, which disassembles as a
VBlank wait loop (`ld hl,$FFAB` / `bit $01,[hl]` / `jr z`). The hit also **pauses the emulator**, so subsequent Lua
`runFrame` calls silently do nothing and PC stays frozen at that value. Two consequences:

1. Do not drive frames from Lua after a watchpoint hit; the session is paused until `c`/`frame`/`n`.
2. The watchpoint hit message itself carries no PC, so the writer has to be identified another way.

### Next: batch debugger scripts via `source`

The console supports `source FILE`, which runs a text file of debugger commands. That removes the per-command UI
Automation round trip (about 1 s each) and makes the debugger scriptable in a repeatable way: write a `.dbg` file of
`watch/w` / `break` / `c` / `dis` / `lw` commands, `source` it once, then read the log widget. This is the mechanism to
build the search on next round - arm one watchpoint, `c`, and have the script stop on the first hit before anything
pauses it behind our back.

`emu:readRegister()` is **not wired up for the GB core**. Asking for `pc`, `a`, `sp`, `bc` and the rest returns values
around 199,000,000 that differ per register - they are pointers to internal structs, not 8/16-bit values. Confirmed from
inside Lua:

```
local v=emu:readRegister("pc")  ->  TYPE=number VAL=199253944
regs: a=199260895 b=199260672 c=199260776 d=199260870 e=199260768 f=199260848
      h=199260927 l=199260843 sp=199278839 pc=199253944 bc=199229544
```

So Lua can step and read memory, but **cannot report the program counter** - which is exactly what is needed to name the
instruction that writes a tile.

## Also learned

- Lua has `io` and `os` available in this sandbox (unlike what the API docs suggest), so a script can write files
  directly instead of needing the socket for output.
- `emu.memory` domains are addressed by **domain offset, not bus address**: `readd vram 9800` returned all `FF` because
  VRAM's base is `$8000`, so the correct offset is `0x1800`. Use plain `read ADDR LEN` (bus space) for tile maps.
- mGBA's Tools menu also has **"Open debugger console…"** and **"Start GDB server…"**. The GDB stub did not open a port
  for a GB ROM. The debugger console uses a different register path than the scripting API and is the next thing to
  test: if `r` prints a sane 16-bit PC there, the plan is to narrow the moment with Lua (step + VRAM compare) and use
  the console to read PC at that point.

## Next steps, in order

1. Open the debugger console and check `r` / `s` give a real GB PC. If yes, the renderer hunt is unblocked.
2. If not, drive PC out of the ROM: patch a candidate call site to store its own address into WRAM, then use Lua
   (`loadFile` + `loadStateFile` + `frame N`) to search candidates automatically - a coverage search rather than a
   debugger.
3. If neither works, the practical fallback is a GB debugger with real watchpoints (BGB on Windows), which is not
   installed and would need to be fetched.

## The `gbdbg` watchpoint harness IS usable from WSL - and it is what the leftover UI labels need

The binjgb harness described above boots and runs the built ROM from WSL (run from the repository root):

```
printf 'frames 400\nshot /tmp/x.png\nquit\n' \
  | "$HOME/gbdbg" build/topnd_en.gbc
```

prints the cartridge header (`CGB_FLAG_SUPPORTED`, `MBC5_RAM_BATTERY`, `2M`), runs frames and writes the PNG. Earlier
notes said the ROM "does not reach the prologue" under binjgb; that was with a bare `frames` run and no input - the title
screen needs `press start` first, exactly like PyBoy.

Command set (read off `tools/gbdbg/gbdbg.c`): `at bt dis drive fbstat frames invoke load press quit read regs save shot
step ticks tiledata tilemap trace watch watchm watchv watchw write`.

**Why this matters now.** Three UI defects are drawn by code that *none* of the PyBoy-visible mechanisms see - no glyph
list upload at `0x0959`, no run draw at `0x52FE`, no per-character placement at `0x158F`, no `0x15F8`/`0x0A64` glyph copy
at the moment they paint:

| screen | watch this screen-buffer cell | expected tiles |
|---|---|---|
| in-game confirm (`はい` / `いいえ`) | `0xD243 + 11*32 + 17` = `0xD3B4` (はい), `+ 24` = `0xD3BB` (いいえ) | `D8 D9` / `D9 D9 DA` |
| status detail row 14 | `0xD243 + 14*32 + 1` = `0xD404` (left label), `+ 12` = `0xD40F` (`ほしいレベル`) | `50 51 52 …` / the right label's tiles |

Watch the **screen buffer** in WRAM, not VRAM: the display-list destination is `0xD243 + row*32 + col`, and a hit prints
the PC of the storing instruction plus `bt`/`dis` around it.

Driving there: `gbdbg` has `press NAME` + `frames N` and no hold primitive, so replay the PyBoy routes with one
`press`+`frames` pair per step (the engine needs A held several frames - a one-frame press is swallowed, see
`docs/re/emulation.md`). Routes: the confirm box needs the Martel's-house walk in `work/stone_hunt.py`; the status detail
is `B`, `down` x5, `A`, `A`, and `right` x2 reaches KLUE's page where `ほしいレベル` renders (`work/yn/klue_sheet.png`).

When the watch fires, that routine is the thing to re-point at letter tiles - and re-pointing it also frees the shared
list's `は い え` slots, which is what `YES` / `NO` has been waiting on.

**Validated in round 3**, on the title menu's first cell (`0xD263`), so the next session does not have to re-derive it:

```
printf 'frames 400\nwatch D263 3000000\nquit\n' | /root/gbdbg .../build/topnd_en.gbc
  WATCH start addr=D263 value=00
  HIT pc=0653 bank=00 00>AA  [00]0x0653: 22   ld [hl+],a   (after 26654 steps)
```

**Round 4 correction - this ROM does not actually boot under `gbdbg`.** The hit above is the boot-time WRAM fill (it
writes `0xAA`, the engine's filler, and PC `0x653` is in the boot code), not the title. Driven for 600 frames and then
`press start` ten times, the screen stays blank, the tile maps read all zero, and PC is stuck at `0x654`; `LCDC=0x91`,
`IE=0x00`, `LY` running. Disassembling around it shows the PC is inside a byte run that does not decode (`0b 0c 0d fc`),
i.e. the game has jumped into data - a binjgb behaviour difference, not a harness setup problem (`binjgb` *does* choose
CGB mode: `IS_CGB = !force_dmg && (cgb_flag == CGB_FLAG_SUPPORTED || ...)`). So the watchpoint idea is sound but needs a
debugger that can run this ROM; **BGB on Windows** is the practical option, or find the jump-into-data cause.

> **This correction is itself wrong - the ROM does boot, and the cause was in the harness (fixed this session).**
> `emulator_run_until` is capped by `max_audio_ticks`: once the audio buffer fills, it returns after ~60 frames whatever
> the target and executes **nothing**. `settle()` and the `frames` command called it directly, so every run past the first
> 60 frames was a silent no-op - which is exactly the observation above: PC frozen at `0x654` (the boot code's save-RAM
> clear), tile maps still zero, a screen that never changes. The "jump into data" reading came from disassembling at a
> PC that was simply not being advanced, and the code at `0x64F` is a perfectly good `memset(HL, A, BC)` that was
> progressing. Dropping the buffer position before each `run_until` (a new `run_frames`, 3 lines) makes `frames 400`
> really run 400 frames; the ROM then boots, reaches the title at ~frame 760 and the prologue normally. Verified by
> `ticks` before and after (97396 for 60 frames, 54893164 for 800).
>
> Consequence: **`gbdbg` is the working watchpoint debugger this project needed**, including VRAM. See "Tile-data
> watchpoint" below.

Round 3 also added a PyBoy-side substitute (`work/store_watch.py`): register an execution hook on every store-instruction
site (`0x22 0x32 0x77 0x12`) across all 128 banks and filter by the target address in `HL`/`DE`. It registers ~21k hooks
and does fire, but it found no write to the confirm prompt's map cell (`0x9971`) nor to the WRAM template at `0xC6CA`
that holds the pair's tile numbers - the write is not a plain store in a mapped bank.

## Round 5: libmgba CAN render the player's savestates - that is how to check screens you cannot reach

`tools/gbdbg/mgbarun.c` (built at `/root/mgba/mgbarun`) loads a ROM plus a **raw 0x11800 GB savestate** and writes PNGs.
The player's `.ssN` files are mGBA savestate PNGs whose `gbAs` chunk is exactly that state, zlib-compressed, so
`work/extract_ss.py` turns one into the raw file mgbarun wants:

```
python -X utf8 work/extract_ss.py build/topnd_en.ss6 work/yn/ss6.state      # -> 71680 bytes (0x11800)
wsl -e bash -lc "cd <repo> && LD_LIBRARY_PATH=/root/mgba/build /root/mgba/mgbarun build/topnd_en.gbc work/yn/ss6.state 60 work/yn/out.png 10:20:DOWN"
```

Two things this settles. The prebuilt libmgba in `~/mgba/x/usr/lib` needs `libavcodec.so.61`, so point `LD_LIBRARY_PATH`
at `~/mgba/build` (the locally built, ffmpeg-free core). And the state loads even into a *different build* of the ROM - it
rendered the save-slot screen from `ss6` under the current build without complaint.

**What it cannot do: drive the game.** Key presses in `first:last:KEY` form are accepted, but the screen does not change
over 460 frames (not even the cursor), so a state cannot be used to make the game *re-draw* a screen on demand. That
matters because a savestate restores VRAM: the tiles stay the old build's until something redraws them, so mgbarun
verifies "the screen as the player saw it", not a change just made.

**The claim above is too strong, corrected in the battle-vocabulary session (round 39).** A savestate cannot be *made* to
redraw, but the game keeps drawing for as long as it runs - and the battle scene in the player's slot-2 state recomposes
the spell-name box above the enemy at **frame 230**. A patch repointing that record was visible on screen through the
state, and that is what proved the bank-71 name reader honours a record's bank byte. Rule of thumb: a state can only show
a patch for a widget the scene *recomposes*, so let the run continue for hundreds of frames before concluding anything -
and read it as text, not as pictures (next section).

## Round 39: `STATE_DUMP` - a savestate run becomes a transcript

Two additions, both in `tools/gbdbg/mgbarun.c`:

```
wsl -e bash -lc "cd <repo> && LD_LIBRARY_PATH=/root/mgba/build STATE_DUMP=1 STATE_EVERY=10 \
    /root/mgba/mgbarun build/topnd_en.gbc work/states/slot2.state 8000 work/run7/st/s"
python -X utf8 tools/research/state_text.py 'work/run7/st/*.st' work/run7/transcript.txt
```

`STATE_DUMP=1` writes mGBA's raw `0x11800` state next to every screenshot (it is the same struct `loadState` takes, so
it can also be fed back in); `STATE_EVERY=N` sets the interval (default 10, matching the screenshots). `state_text.py`
then decodes every BG and window cell of each state through the font sheet, prints only the rows that changed and the PC,
and marks rows that contain kana. On the battle state that is how `ファイアボール` was caught being redrawn at frame 230 -
a PNG diff would have said only "the picture changed".

Two practical notes: a state is 71,680 bytes, so 8000 frames at `STATE_EVERY=10` is ~57 MB (write them under `/tmp` or a
gitignored `work/` path); and the PC in the header tells "redrawn" from "frozen" without guessing - from frame ~1080 this
battle state sits at `0D:4859` forever, on a white screen, identically on the Japan ROM.

## Round 6: the three "watchpoint" routes in this repo are all dead ends - measured, with numbers

**Superseded this session.** The first row of the table below was a harness bug, not a core behaviour difference: the
`frames`/`settle` path never advanced past ~60 frames because `emulator_run_until` is capped by the audio buffer (see the
correction above). With that fixed, `gbdbg` boots this ROM, reaches the title at ~frame 760, and its watchpoints work -
the title's subtitle box was found and patchable with them, and so were the loader and the prepass behind it. The table
is kept because the mgbarun and PyBoy-hook rows are still true.

Everything below was measured on `build/topnd_en.gbc`, so the next session does not have to re-derive it. The short
version: **there is currently no working way to find the instruction that writes a given cell on this ROM.** That is the
single blocker behind the in-game `はい`/`いいえ` widget, the status-detail row-14 labels and the name entry.

| route | verdict | evidence |
|---|---|---|
| `gbdbg` (binjgb) watchpoints | **works once `run_frames` is used** (was: "ROM does not boot") | the blank screen and the frozen PC were the audio-capped `settle`; fixed this session. `watchtd` found the box's tile writer in one run |
| `mgbarun` (libmgba) | **renders, cannot drive** | loads a raw `0x11800` state and writes correct PNGs, but `first:last:KEY` presses change nothing over 460 frames; a cold boot renders with a broken palette (green/black logo) because the state carries the CGB palettes and a fresh boot does not |
| PyBoy bulk execution hooks (`work/store_watch.py`) | **silently useless above ~100 hooks** | 1 hook on `0x40C1` fires 15 times on one press; 100 hooks on bank 5 store sites fire 4 times in 400 frames; **1370 hooks fire 0 times**, and 21344 fire 0 times. So "the watch found no write" from rounds 3-5 was a broken harness, not evidence about the game |

### Tile-data watchpoint (added this session)

`tools/gbdbg` gained four commands, and they are what made the title art findable:

| command | what it does |
|---|---|
| `watchtd ADDR MAXFRAMES [VALUE]` | two-pass watch on a VRAM tile-data byte: find the frame it changes in, rewind, then step instructions and report the PC, bank, registers and callers of the write. `VALUE` (hex) waits for that specific value, which is how the *art* write was separated from the earlier 0xFF fill |
| `atde PC MAXSTEPS REPS LO HI` | stop at `PC` only when `DE` is in range - needed because every graphics record runs the same stager |
| `athl PC MAXSTEPS REPS LO HI` | same for `HL`, which identifies a record by its stream pointer |
| `td ADDR` | print one VRAM byte |

VRAM bytes are read straight out of `e->state.vram`, not through the bus: `emulator_get_tile_data` rebuilds a 256x192
texture per call (49k pixels) and was far too slow to run once per stepped instruction.

Two extra facts worth keeping. A savestate restores VRAM, so any verification that loads a state renders **the old
build's tiles** - a ROM change cannot show up until the screen is redrawn by gameplay. And the in-game confirm box's 15
glyph commands on an A press are the *description* text (`LIFE EXPERIENCE` is 15 characters); the `はい`/`いいえ` cells are
written by something else entirely, so following the glyph-command hook does not lead to the pair.

What actually unblocked it (this session): **`gbdbg` itself**, once `run_frames` dropped the audio-buffer position before
each `run_until`. No new emulator was needed; the "jump into data" was a harness artefact. BGB is no longer required, and
the hand-rolled instrumented build is not needed either.

## Round 7: what the confirm box's はい/いいえ actually are (measured)

The VRAM page dump settles the mechanism. With the in-game box on screen, tiles `D0`-`E9` identify as:

```
D0..D7  (no font match - leftovers)
D8 は   D9 い   DA え   DB L  DC I  DD F  DE E  DF space  E0 E ... E9 E   ("LIFE EXPERIENCE")
```

and **before** the press the same tiles read `はいえ EVERGREEN, LOVE`. So the box always draws the pair into the same
three page slots and the description after it:

- the pair is **page slots 8, 9, 10** of a page based at `0xD0` - which is why the cells hold `D8 D9` / `D9 D9 DA`;
- the description starts at slot 11, so the box's message stream begins with the pair;
- the glyphs are **cached**: wiping tiles `D8..DA` in VRAM and pressing A still writes the cells (`02 D8 D9` reappears) but
  does not re-upload the glyphs, and wiping the page buffer at `0xC6C0..0xC700` does not force an upload either. A patched
  printer therefore only shows up on the **first** box of a session.

New lead: bank 0 **`0x15AE`** stores the kana code `0xCA` (は) just before pointing `0xC6C8` at that page buffer:

```
15AE: af         XOR A
15AF: ea 19 c7   LD (0xC719),A
15B2: 21 ea c6   LD HL,0xC6EA
15B5: 3e ca      LD A,0xCA        <- は
15B7: 22         LD (HL+),A
15B8: 36 c6      LD (HL),0xC6     -> 0xC6EA holds the pointer 0xC6CA
15BA: cd c4 15   CALL 0x15C4      (0x15C4 computes a VRAM address from 0xC704/0xC705)
15BD: 21 c8 c6   LD HL,0xC6C8     (the buffer whose contents hold D8 D9 DA ...)
```

`0x15B6` and `0x15B7` were patched to `'Y'` in scratch ROMs and neither changed the pair, **but those tests were invalid**
- a loaded state reuses a cached page, and the fresh-boot walk is position-dependent so it never opened a box. Re-running
both patches on a route that reaches the box's *first* appearance is the first thing to do next round.

## Round 8: the pair comes from the FONT glyphs - and `0x15AE` is not what prints it

Two results that narrow the search, both measured:

1. **The box's page tiles are copies of the font glyphs.** Rewriting the font's は glyph to the shape of `Y` (and え to
   `N`) in a scratch ROM (`work/font_swap.py`) changes tiles `D8` and `DA` accordingly. So the box really does print codes
   `0xCA`/`0xB2`/`0xB4` through the normal text engine; nothing exotic is going on.
2. **The page is already warm before any box opens.** A fresh boot to the first gameplay frame shows tiles `D8..DA` holding
   は/い/え with the map cells still showing the room - so the pair is printed during startup/first text, not when a box
   appears. That is why wiping the tiles or the page buffer and then opening a box never re-uploads them
   (`work/cold_page.py`: three different wipe ranges, all still `cells D8 D9`, page blank).
3. **`0x15B6`/`0x15B7` patched to `'Y'` on a fresh boot changes nothing** (`work/fresh_box.py`, now made valid by checking
   the *page* rather than a box). So bank 0 `0x15AE` merely *computes* with `0xCA` on some other path.
4. The engine flushes its glyph commands through **`0x15F8`**, which on a boot takes 7 calls with `A=0x03` and `HL` walking
   `0xC74B`, `0xC753`, `0xC75B`… (8-byte records in WRAM) - i.e. the queue the glyph commands are appended to. The tile
   values written to VRAM come from those records, so dumping the queue at boot is the next place to look for `D8 D9 DA`.

Also ruled out by byte search: no ROM string, packed table (`CA B2 B2 B4`), count-prefixed payload (`02 CA B2`), WRAM copy
of the codes, or pre-rendered tile block exists - the only occurrence of は's glyph in the ROM is the font itself, and the
7 sites containing `B2 B2 B4` are ordinary dialogue ("いいえ・・・").

One decisive detail about *this* engine: a single PyBoy hook is reliable, and `RegisterFile` has **no `BC`/`DE`/`HL`
properties for pairs** - `r.B`, `r.C`, `r.D`, `r.E`, `r.HL` are separate (using `r.BC` raises inside the hook and the
exception is swallowed, which silently produced "0 calls" twice).

### Round 8, continued: the upload happens at game start, and not through the known routines

Sampling tile `D8` through a boot (`work/pair_when.py`) says the pair appears exactly when the load screen's OK starts the
game:

```
after boot (title)        tile D8 = .
after START               tile D8 = .
after CONTINUE            tile D8 = .
after OK                  tile D8 = は      <- here
```

and the glyph queue flushed at that moment (`work/queue_dump.py`) holds **8-byte records of the form
`[VRAM dst][ROM src][map dst][count]`**:

```
b0 8d  eb 5d  64 99  db 03      = VRAM 0x8DB0, ROM 0x5DEB, map 0x9964, 3 glyphs
```

Seven of those start at `0x8DB0` (page slot 11, the description) - none at `0x8D80` (slot 8). Hooking the other known
upload/placement routines one at a time at the same moment finds nothing either: `0x158F` 27 calls with no VRAM
destination and no kana in `A`; `0x0A64` 5 calls (the fill, `A=07`, `DE` = a map address); `0x15F8` the same 7 queue
records. So the は/い/え copy into page slots 8/9/10 is a **direct font-to-VRAM copy through a routine not yet identified**,
which is the single remaining piece: with it, patching three bytes turns the pair into `Y`/`N` everywhere.
