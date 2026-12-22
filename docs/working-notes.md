# Working notes

Lessons from earlier sessions that still apply. `AGENTS.md` has the commands and the hard rules; `docs/re/` has the
technical detail.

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

## Text rules learned the hard way

- A page break may not fall inside a word (guarded). Padding beyond that is a per-line choice.
- Lines marked "leave" in the script comments are decisions: `0640AD` keeps its trailing `...`, and `091423` page 7 keeps
  `THE DAYS I RACED THE WORLD`.
- The dialogue's `.` is stored as `0xA1`, and a dash is written `=`. Both are deliberate.
- The portraits glitch in the Japanese ROM too; that is not our bug.
