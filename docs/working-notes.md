# Working notes

Lessons that still apply. [`building.md`](building.md) has the commands; [`re/`](re/README.md) has the technical detail.

## Tools that work

| Tool | Use |
| --- | --- |
| PyBoy with `tools/research/nd.py`, `tools/qa_routes.py` | driving the game from a script |
| `tools/research/gbdis.py` | static SM83 disassembler |
| PyBoy `hook_register(bank, cpu_addr, cb, ctx)` | names the ROM byte a routine reads |
| `tools/research/text_census.py` | every glyph list and tile run in the ROM, and what still decodes as Japanese |
| `tools/research/audit_vwf_fallbacks.py` | pages that fall back to the old font or overflow a row |
| `tools/repoint.py --spaces` | free space for relocated text |
| `mgbarun`, `mgbawatch`, `gbdbg` (WSL) | render savestates and set watchpoints (`docs/re/debugging.md`, `watchpoints.md`) |

## Where text lives

| Path | What |
| --- | --- |
| `script/translations.txt`, `script/manual.txt` | dialogue; `manual.txt` wins |
| `script/vwf_expanded_text.py`, `script/vwf_review_text.py` | long VWF dialogue; the review file wins |
| `script/menu.py` | menu and UI patches |
| `script/repoints.py` | text that is moved and re-pointed: place names, item names |
| `script/names_en.txt` | battle vocabulary (`tools/name_patch.py`) |
| `tools/costume_names.py`, `tools/quiz_answers.py` | costume names; answers the player types |
| `tools/form_descriptions.py`, `tools/title_art.py` | costume descriptions; the title's subtitle box |

## Traps

1. **A glyph list is shared by every string on the screen.** Do not edit its slots in place: relocate it and append
   letters (`menu_patch.relocate`). Its base is `prefix[0] + prefix[2]`, and its length includes the 3-byte prefix.
2. **A `relocate` ref is the operand, not the opcode.** One byte too early turns the load into another instruction, and
   the build cannot notice. Check menu changes by driving the screen.
3. `0x00` inside a run is a placeholder the engine fills in. Keep it.
4. **Tiles 0xE0-0xEB are the party-name field.** A list that runs into them corrupts names on every later page.
5. **The first byte of every bank is the bank's number, not text.** Overwriting it white-screens the scene.
6. A screen can have more than one code table: the name keyboard has one per page, selected by `0xD721`.
7. Tile numbers below `0x80` are not at `0x8000 + n*16` when LCDC bit 4 is clear.
8. **Measure, never infer**: read the tile map and compare tiles with the font sheet. "Those bytes never occur" only
   covers the regions you searched.
9. A savestate made on another build carries that build's VRAM, so it can hide or fake a bug.
10. A white screen is not always a hang, and a freeze in one emulator is worth checking in a second one.
11. **A tool that checks its own output proves little.** The old patch maker passed its round trip for 43 releases while
    writing files no patcher could read (D52).
12. **A run can open with a length-prefixed data record that decodes as kana.** Overwriting the one at `0x9AC0D` crashed
    the chest scene, because the game reads a length of 0 as 65536 bytes. Declare such a run in
    `charmap_solved.DATA_PREFIX`.
13. **Never drive the emulator with fixed frame waits.** A press is swallowed while text is still typing, so the script
    silently reads the previous page. Use `nd.py` (`open_prologue`, `prologue_page`, `settle`).
14. The character table is solved and generated from `tools/research/charmap_solved.py`. Unknown codes are left out on
    purpose: identify the glyph tile, do not guess.
15. The known pointer tables are not in order and short strings are reused a lot. An edit that changes a length needs a
    repoint plan.
16. The VBlank queue pointer addresses the leading `0x03` command, but the copy hook at `00:15F8` gets a pointer to the
    copy header after it. Read its source at `HL+2` and capture the finished map write at `01:4D10`.
17. Keep interrupts off from before `CALL 0x04F7` until its return stub restores the caller's ROM bank. Otherwise a VBlank
    can hit while bank `0x80` is mapped and corrupt the dialogue.
18. mGBA savestates do not load in PyBoy. Use the battery save or make a PyBoy checkpoint.

## Text rules learned the hard way

- Write menu text and dialogue in capitals. The build converts both (D56, D57): `tools/dialogue_case.py`, `tools/menu_case.py`.
- The menu printer and the dialogue renderer read some of the same strings. A small letter the dialogue renderer may draw
  needs a mark in its bitmap, or it comes out as kana: place names did, until `menu_case.mark` marked every cased string.
- A dialogue line is 128 px, about 28 characters, two lines a page. Menu text is packed into 8x8 tiles: about 13 letters in 8.
- A name in a menu is measured in pixels, not letters. Change it in `script/menu_name_list.py`, and in the dialogue that quotes
  it (`script/vwf_review_text.py`).
- Text that passes through RAM must be in capitals: there, a-z are the kana of Japanese saves.
- The Japanese ROM already has English song titles and credits. Copy them as they are.
- `ND1 Walkthrough.htm` (ThiagoSimoes, 2002) is a cross-check for terms only (D2). Never copy its prose.

- A page break may not fall inside a word (guarded). Padding beyond that is a per-line choice.
- Lines marked "leave" in the script comments are decisions: `0640AD` keeps its trailing `...`, and `091423` page 7 keeps
  `THE DAYS I RACED THE WORLD`.
- The dialogue's `.` is stored as `0xA1`, and a dash is written `=`. Both are deliberate.
- The portraits glitch in the Japanese ROM too; that is not our bug.
