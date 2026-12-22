# Narikiri Dungeon GBC English

Unofficial English fan translation of **Tales of Phantasia: Narikiri Dungeon** (Game Boy Color, Namco, 2000).
The game was released only in Japan; every menu, dialogue line and battle term is translated here.
This repository holds the source text, build tools and patch notes - no game data.

- **Current release candidate:** RC2 - [release notes](docs/release-notes-rc2.md)
- **Optional addon:** faster text and battles, automatic running - [guide](docs/qol-addon.md)
- **What is open:** [status](docs/status.md)

**Just want to play?** Download a patch from [Releases](../../releases), or build one from your own dump with the
[build steps](#build-your-own-patched-rom) below.

**Found a bug?** [Report it](../../issues/new/choose) - untranslated text, typos, overflow or crashes. Attaching a
savestate helps most.

## Screenshots

Taken at RC1; a few labels have changed since. The full gallery is in [`docs/screenshots/rc1/`](docs/screenshots/rc1/).

| | |
|:---:|:---:|
| ![Title screen](docs/screenshots/rc1/01_title.png)<br>**Title screen** | ![Story dialogue](docs/screenshots/rc1/03_story_vwf.png)<br>**Story dialogue** |
| ![Olive Village](docs/screenshots/rc1/05_village_olive.png)<br>**Olive Village** | ![World map](docs/screenshots/rc1/06_world_map.png)<br>**World map** |
| ![Pause menu](docs/screenshots/rc1/08_pause_menu.png)<br>**Pause menu** | ![Costume list](docs/screenshots/rc1/09_costume_list.png)<br>**Costume list** |
| ![Accessory preview](docs/screenshots/rc1/15_accessory_stats.png)<br>**Accessory preview** | ![Witch Tower dungeon](docs/screenshots/rc1/11_tower_dungeon.png)<br>**Witch Tower** |

## Patching

| Patch | Apply to | Result |
| --- | --- | --- |
| `Narikiri Dungeon GBC English RC2.bps` (197,124 B, SHA-1 `77fa2699970f6724da393c54501defcc9ddbe35c`) | the 2 MiB Japanese dump, SHA-1 `ef322f4160ceebd8da67758ebd73225190af6d23` | 4 MiB ROM, SHA-1 `ee912a3bb7e315d549818a24cfd2686afd9afa11` |
| one QOL addon patch (optional) | the RC2 ROM from the first step | see the [addon guide](docs/qol-addon.md) |

- The patch grows the ROM to 4 MiB, so there is no IPS version: IPS cannot describe that.
- Keep a copy of your battery save before switching builds, and cold boot after patching.
- **Do not use `.bps` files from RC1 or the Betas.** They were written in a non-standard format that normal patchers
  cannot read.
- Do not share patched ROMs; only patches are distributed here.

## Status

| Area | Status |
| --- | --- |
| Story and dialogue | Every extracted line is in English, in a variable-width font; no page overflows its box |
| Menus and battle | English menus, item names, place names and 544 battle names |
| Checks | `tools/check.py` 49/49, including a cold boot |
| Not verified yet | A full playthrough, real hardware, and a few screens listed in [`docs/status.md`](docs/status.md) |

The Japanese series logo, copyright line and cartridge header are kept as branding; only the subtitle box is translated.

## Build your own patched ROM

Needs Python 3.12+ with Pillow, your own dump of the Japanese game, and the CC0 font
[Pixuf](https://www.dafont.com/pixuf.font) saved as `fonts/Pixuf.ttf` **next to** the repository folder, not inside it.
The boot check also needs PyBoy and numpy (`python tools/setup_emu.py`).

```sh
# Copy your dump to rom/Tales of Phantasia - Narikiri Dungeon (Japan).gbc
# 2,097,152 bytes, SHA-1 ef322f4160ceebd8da67758ebd73225190af6d23
python -X utf8 tools/check_rom.py

# Build build/topnd_en_vwf.gbc, then run the 49 checks
python -X utf8 tools/build.py
python -X utf8 tools/check.py
```

To cut a release (RC2 shown):

```sh
python -X utf8 tools/snapshot_build.py 2
python -X utf8 tools/make_bps.py --target build/topnd_en_rc2.gbc --out "dist/Narikiri Dungeon GBC English RC2.bps"
python -X utf8 tools/build_qol.py --source build/topnd_en_rc2.gbc --bps 2
```

`tools/build.py` first makes a 2 MiB classic-font ROM, `build/topnd_en.gbc`, and then adds the variable-width renderer. The
2 MiB ROM is only an intermediate step.

## What's here

| Path | What it is |
| --- | --- |
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tbl/narikiri.tbl` | Character table, generated (see `docs/re/text.md`). |
| `tools/` | Build chain and checks; `tools/research/` and `tools/gbdbg/` hold the reverse-engineering tools. |
| `docs/status.md`, `docs/decisions.md` | What is true and open now; rulings with their reasons. |
| `docs/working-notes.md` | Traps and conventions worth knowing before changing anything. |
| `docs/re/` | Reverse-engineering notes: ROM layout, text engine, renderer, menus, emulators. |
| `docs/fonts.md` | Fonts and their licences. |
| `docs/archive/` | Finished reviews, old release notes and the full development log. |
| `AGENTS.md`, `.claude/agents/` | Instructions for coding agents (`CLAUDE.md` points to `AGENTS.md`). |

`main` is the only development branch. Older lines of work are kept as `archive/...` tags.

## Reference material

`ND1 Walkthrough.htm` (ThiagoSimoes, 2002) is a menu/term glossary used only to cross-check terminology - see
`docs/decisions.md` D2. Its prose is not reproduced here.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The dialogue font is Pixuf by erytau (CC0). The original Japanese text in `script/` is
Namco's and is included only so the translation can be checked against it. Tales of Phantasia: Narikiri Dungeon is (c)
Namco / Bandai Namco Entertainment; this project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
