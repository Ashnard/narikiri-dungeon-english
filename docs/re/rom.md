# ROM layout

Dump: SHA-1 `ef322f4160ceebd8da67758ebd73225190af6d23` (see `rom.sha1`). 2 MiB, 128 banks of 0x4000.
Cartridge type 0x1B (MBC5+RAM+BATTERY), 16 RAM banks, CGB flag 0x80, title `TOPNARIKIRIAN6J`.

## Entry

- `0x0100`: `00 C3 50 01` -> JP `0x0150`; `0x0150`: `C3 17 40` -> JP `0x4017` (bank 1). **verified** (static).
- `0x0154` starts a helper: `D9 D9 E5 6F 87 85 E1 85 6F 7C CE 00 67 2A EA D4 C8 ...` - multiplies `A` by 11 and
  reads a 14-byte entry from `0x6700`-relative table; the 14-byte entries look like font/width records.
  **verified** (static); meaning of the fields still unknown.

## Bank map (what a bank holds)

Determined by decoding banks as text, by the English patch's `v009m` diff (that patch only touched text and
pointer tables, so its diff marks text regions) and by the emulator (screens). **verified by diff + decode**;
"code" vs "data" is a classification, not a disassembly.

| Banks | Contents |
|---|---|
| 0-2 | code, plus bank 0 `0xC000..0xD000` **dialogue text with length-prefixed pointers** (`len,lo,hi` triples), string table `0xC21D..0xC3A0` |
| 3-5 | text (bank 3 starts with a 16-bit pointer table at `0xC000`) |
| 6-8, 10, 13-28 | code and tables; 14 is mostly zeros |
| 9, 11-12 | mixed code/text |
| 29-40, 42 | dialogue text, each bank begins with a 16-bit pointer table (`0x0003 0xD9 ...`); 33/38/40 begin with `03 D9 <byte> <byte>` |
| 43-52, 55, 57-59 | graphics (2bpp tiles, high byte entropy, `FF` fill) |
| 53-54, 56, 60-65, 67-76 | mixed graphics + code |
| 38 | song titles in English ("OLIVE VILLAGE", "FIELD OF SUNSET", ...) - shipped in the JP ROM |
| 70-79 | font/graphics; bank 70 has code at `0xC000` |
| 88-123 | compressed-looking data (code and graphics both possible) |
| 121-125 | big 16-bit pointer tables at the bank start (`0x1E4000`-style: `x9 00 40 90 40 05 01 01 ...`), non-monotonic; values in `0x4000..0x7FFF`; target unknown. **guess**: actor/scene script tables |
| 126-127 | empty |

## Hardware registers the game touches

- `FF56` unknown write, `FF1B` unknown reads (mGBA warning spam) - the game pokes registers a real DMG/CGB
  ignores there; harmless. **verified** (mGBA log).
- Boot clears `0xC5xx` (`LDIR 0x2180 -> 0xC500`, 0x80 bytes), writes `0xC000..0xC0FF` font/VRAM shadow, and runs the
  charmap builder at `0x4D29` which calls `0x04F7` (hlow -> `0x6700..0x67C0` or `0x60..0xAB`/`0xF1..0x0F`). **verified**
  (static + trace of PC over time).
