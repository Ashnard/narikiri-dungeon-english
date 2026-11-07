# Project page

This repo appears on the Minh-Nhat Ton-That Localization site
(https://minhnhattonthat.github.io/minhnhat-tonthat-localization/) via the
`fan-translation` topic plus a platform topic (`gbc`, `gameboy`, `snes`, `gba`, `nds`, `psx`, `psp`).

- Put up to 4 in-game screenshots in this folder (png/jpg/gif/webp; first 4 by filename are shown).
  Currently present:
  - `01_title.png`, `02_prologue_text.png` - the **unmodified Japanese ROM** (source state, kept for reference).
  - `03_build_prologue_1.png`, `04_build_prologue_2.png`, `05_build_found_him.png`, `06_build_mine_now.png` - the
    **translated build** running in the emulator. These are the ones worth showing.
  - `32_title_subtitle_english.png` - the translated build's title screen (`NARIKIRI DUNGEON` in the red box),
    `33_start_menu_with_save.png` - the start menu as a returning player sees it, from an existing save, and
    `34_battle_names_japanese.png` - a battle from the player's slot-2 savestate, showing the last Japanese left
    (`ゆみ` and `ビー`, see `docs/handoff-battle-names.md`), and `35_battle_name_english.png` - the same battle's name
    box before and after beta4's battle-vocabulary pass (`ファイアボール` -> `FIREBALL`). The site shows the first four by
    filename, so to put any of these on the project page one of `01`-`04` has to be replaced or renamed - that is a page
    decision, not a build one. `36_narration_tiles.png` is the intro narration's 128 tiles at 8x with their tile numbers
    (an editing aid for redrawing it, not a screen shot).
  - `37_name_entry_ascii.png` - the name-entry keyboard typing ASCII, `38_stats_labels_english.png` - the STA page with
    its seven stat labels and three headings in English (verified on all three characters),
    `39_personality_labels_japanese.png` - the personality page, whose trait labels (`すなお` `ひょうきん` `おもやり`) are
    still Japanese and are the next job, and `40_location_banner_english.png` - the location banner that appears on
    entering an area (`NARI HSE`), the same widget the world map uses for its place name.
  - `41_name_entry_mode_page.png` - the name screen after MODE: the same Latin keyboard as page 1 (it used to draw stale
    tiles), with `MLCU` typed there; `42_name_entry_page1.png` is page 1 for comparison.
- `docs/cover.jpg` is added automatically from IGDB. Replace it to fix a wrong match.
