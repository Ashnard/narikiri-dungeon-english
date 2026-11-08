# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to
  verified before code depends on it.

Addresses are for the dump in `rom.sha1` (SHA-1 `ef322f4160ceebd8da67758ebd73225190af6d23`, "Tales of Phantasia -
Narikiri Dungeon (Japan).gbc", 2 MiB, MBC5+RAM+battery, CGB flag 0x80, title `TOPNARIKIRIAN6J`).

| File | Covers | State |
|---|---|---|
| [rom.md](rom.md) | ROM layout, banks, what is code vs data | verified (bank map, by emulator runs) |
| [text.md](text.md) | encoding, string layout, terminators, charmap | **partly verified** - block layout derived, kana/kanji codes open |
| [font.md](font.md) | glyph sheet, dialogue tiles, screen layout | verified (tiles read off the frame) |
| [graphics.md](graphics.md) | the title screen's layers, the tile-stream format, the record that draws the subtitle box | verified (decode == live ext-RAM dump, and the build renders it) |
| [emulation.md](emulation.md) | headless emulator harness (PyBoy), how evidence is produced | verified (screenshots + RAM reads) |
| [repoint.md](repoint.md) | relocation and re-point: the engine, the data table, the pointer encodings, free space | verified (rebuild is byte-identical to the shipped ROM) |
| [menu.md](menu.md) | menu/UI screens: frame rows, runs, glyph lists, the map-name table, **the census of screens still Japanese** | verified (patch-and-observe on each translated screen) |
| [name-entry.md](name-entry.md) | the name screen: handler, key-code groups, the MODE page | verified (typed on both pages) |
| [debugging.md](debugging.md) | `tools/gbdbg`: headless watchpoints, why mGBA cannot step a state | verified (found the VRAM store) |
| [watchpoints.md](watchpoints.md) | `mgbawatch` usage and the findings so far | verified |

## Open questions

1. `text.md`: the kana and kanji codes. The *block layout* is derived (punctuation / ASCII / kana / kanji) and ASCII
   is verified, but the hiragana block's offset is not proven - two candidate bases survived every check so far.
2. `text.md`: where the pointer tables for dialogue live (candidates: length-prefixed `len,lo,hi` in bank 0 around
   `0xC000..0xD000`, and a 16-bit table per bank - both unproven).
