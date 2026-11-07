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

## Next targets

- `0xC693` with `WATCH_NEW=11` on a route that reaches the status page, to get the `B=0x11` caller.
- The page encoder: compare the JP page stream at bank 3 `0x6048` with the page font at bank `0x26` `0x58FC`;
  identify the code/glyph/length/end bytes and encode the English page.
- The MARTEL page end: `0xCCE7` and `0xFFD4`, plus the page decoder `0x24B3`; watch `CCE7` for the value `2`
  and compare JP/EN.
