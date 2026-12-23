# Graphics: the title screen and the compressed tile format

Everything here is **verified** unless marked otherwise; each claim names the test that proves it.

## What draws the title screen

| layer | what | proof |
|---|---|---|
| BG, map `0x9C00` | the series logo, the red `なりきりダンジョン` box, the vines | the box's pixels are in the BG tile data and the BG map points at those tiles; `work/title_layers.py` renders the frame with the BG and the sprites separated |
| window | `PUSH START`, `©藤島康介`, `©2000 NAMCO LTD., ALL RIGHTS RESERVED` | `LCDC=0xEF` has bit 5 set (window on), `WY=120`, `WX=7` - the prompt and copyright lines sit in the bottom 24 rows |
| OBJ | the vine decoration at x 104..152, y 16..80 (8x16 sprites) | 24 live OAM entries, dumped by `work/title_layers.py` |

`LCDC` is **0xEF**: bit 3 set, so the live BG map is **`0x9C00`**, not `0x9800`, and bit 4 set, so tile data is the
unsigned `0x8000` table. An earlier session read `0x9800`, found only the fill tile `0x20`, and concluded from `BGP=0x00`
that the title was sprite-drawn - both wrong. `BGP` is ignored in CGB mode (the title uses the GBC palette), and the
map that matters is `0x9C00`.

With `SCX=0, SCY=104` the box is:

```
map row 21 (screen y 64..71): 13 tiles at x 40..143   -> tiles 8E..9A
map row 22 (screen y 72..79): 12 tiles at x 48..143   -> tiles 9B..A6
```

25 consecutive tiles in map order. The box's own footprint is x 48..143, y 67..78: a 1px white border with a ~91 x 10 px
interior. Palette indices inside it: **0/1 = white, 2 = dark red (96,0,0), 3 = black**, and the lettering is index 0.

## The tile stream format

The title's tiles are **not in the ROM verbatim** - no tile, no 16-byte transform of one, and not the 25-tile block. They
are produced at load time by the graphics stager, so the loader had to be caught rather than searched for.

How it was found: `tools/gbdbg` gained a **tile-data watchpoint** (`watchtd ADDR MAXFRAMES [VALUE]`, which reconstructs a
VRAM byte from the emulator state and steps instructions until it changes). `watchtd 89C1 900 B8` reported

```
HITTD pc=0E48 bank=00 FF>B8  [00]0x0e48: 12  ld [de],a  HL=B642 DE=89C1 BC=3CFC
```

i.e. a 6-bytes-per-blank-period copy loop at bank 0:`0x0E38` (`LD A,(HL+) / LD (DE),A`, polling `STAT` before each batch)
feeding VRAM from ext RAM. Watching the ext-RAM side instead (`watch B560 4000000`) named the stager: bank 0:`0x02FC`.

| address | role |
|---|---|
| `0x02B3` | record loader. Reads a **9-byte header**: `[type][len_lo][len_hi]` then 6 more bytes (`HL += 7` from `record+2`), and streams from `record+9` for `len` bytes |
| `0x02C1` | `CP 1 / JP C,0x0673` - **type 0 is a plain copy** of `len` bytes to `DE`; `RET NZ` - any other type is ignored |
| `0x02CB` | type 1: map bank 1, `CALL 0x43D7` (rebuild the ring), restore the bank |
| `0x02E3..0x030C` | the mask loop: literal path |
| `0x030D..0x0331` | the mask loop: back-reference path |
| `0x43D7` (bank 1) | prepass: `memset(0xA000, 0, 0x0FEE)`; for `b = 0..255` write `b,00` **four times** at `0xA000 + b*8`; then `b,FF,b,FF,b,FF,b` (**seven bytes**) at `0xA800 + b*7` |
| `0x0E38` (bank 0) | VRAM-safe copy (6 bytes per `STAT` poll); this is what moves the staged tiles into VRAM |

The stream:

```
mask byte every 8 tokens, consumed LSB first (RRCA)
  bit set   -> one literal byte from the stream, written to DE and to the ring at BC
  bit clear -> [ptrlo][ptrhi]: copy ((ptrhi & 0x0F) + 3) bytes from the ring at
               ((0xA0 | ptrhi >> 4) << 8 | ptrlo), wrapping inside 0xA000..0xAFFF
DE advances one byte per written byte; BC starts at 0xAFEE and wraps the same way (RES 4,B)
```

So DE is the real destination and BC is a 4 KB **dictionary** that grows as the record writes: the ring holds the output
18 bytes behind the write pointer, and everything the prepass put there ahead of it. The record ends when the stream
pointer reaches `record + 9 + len`, which is why a replacement stream has to be **exactly** as long as the original.

The eighteen bytes at `0xAFEE..0xAFFF` are the one part the prepass does not define - they still hold the *previous*
record's output. Decoding the shipped record is byte-identical whether they are zeroed or not (checked), which is what
makes the format reproducible from the ROM alone; `tools/title_art.py` refuses to emit references into them.

## The record that draws the subtitle box

| | |
|---|---|
| file offset | `0x10795C` (bank 0x41) |
| header | type `1`, length `0x050D` (1293), so the stream runs `0x107965..0x107E72` |
| output | ext RAM `0xB000..0xB6FF` (1792 bytes = 112 tiles) |
| the box | output `0xB560..0xB6EF` (400 bytes = the 25 tiles) |

The whole record decodes to the shipped tileset, and the decode equals a live dump of ext RAM `0xB000..0xB6FF` taken at
frame 759 (before the VRAM copy), so the model is verified in both directions. The box is exactly one token span of the
record, but a span-only replacement cannot work: the first token sits inside a mask group whose mask byte precedes it.
`tools/title_art.py` therefore re-encodes the whole output at the same stream length, with the box replaced.

## The words after a battle (D62)

Record `2A:690B` (type 1) holds 60 sprite tiles for the result screen, loaded at `0B:5347` through `B000` to VRAM `8480`: big digits,
EXP, CP, GALD, then three 24x16 words of three 8x16 sprites each: level up (sheet tile 38, VRAM `6E`), new skill (44, `74`) and
class master (50, `7A`). `0B:5001` picks the word from bits 0, 2 and 1 of `C`. `tools/battle_words.py` puts a redrawn type 0
copy in bank `0xA5` and points the loader at it. To see a word that was not earned, change `C` at `0B:5001`.

## The card after the opening credits (D66)

Record `17:7BE9` (type 1, 128 tiles) is a 16 x 8 tile picture with the text "そして… 13年の月日が流れました…", loaded at `04:7038` through
`B000` to tiles `20`-`9F`; the map shows them in order from column 2, row 5. `tools/story_card.py` puts an English type 0 copy at
`A5:4500`. All type 1 records of the Japanese ROM were unpacked and looked at: no other picture with Japanese words was left (29 found).

## The English title screen (D59)

`tools/title_screen.py` changes the main build only; the drawings are in `script/title_drawings.py`. The set-up code is at
`0A:6233`. Each picture is loaded by `ld a,bank / call 06D9 / ld hl,address / ld de,target / call 02AA`, so a new picture can
sit in any bank. The new ones are type 0 records in bank `0xA2`.

| Record | Goes to | What |
|---|---|---|
| `41:795C` | `B000`, then tiles `38`-`A7` | logo (`39`-`8D`) and red box (`8E`-`A6`). Also loaded at `0C:714A` for a second screen, in inverted shades |
| `3C:4CF2` | `8140` | 24 tree sprites **in front of** the logo, with a hole in its shape. A new logo needs new sprites |
| `3C:4001` | `B000`, then `9200` | the whole tree, as background tiles; the sprites are cut from it |
| `41:7F18`, `3D:7D46`, `3D:7E3B` | tiles `01`-`07`, `08`-`1D`, `21`-`32` | the copyright strip |

- The logo's map is the type 0 record `3E:7F49`: width 19, height 8, then the cells. The palette map is `40:7FCC`: the same
  cells without the two header bytes. Palettes go to `C540` (0), `C548` (1, 2) and `C558` (3).
- The shading (D60) is one palette per row of tiles: palettes 4-6, unused before, are loaded together with palette 3 from
  bank `0xA2`, and a new palette map gives them to the logo's rows. The second screen keeps its own map.
- The strip's map is made by the calls at `0A:6424`-`6452` (address, count, first tile). The artist's name needs 11 tiles in
  its row, so the strip uses tiles `01`-`1F` and `21`-`34`, and the late copy at `0A:621C` takes `0x140` bytes, not `0x120`.
- The lower edge of the Japanese letters is stored in the top rows of the red box's tiles.

## What is still unknown

**Record type 2** (seen at `0x04B95C`, `0x0D795C`) is not decoded. Header bytes 5-6 are the length of the unpacked output.
