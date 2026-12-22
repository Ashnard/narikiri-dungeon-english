# Narikiri Dungeon GBC English

Unofficial English fan translation of **Tales of Phantasia: Narikiri Dungeon** (Game Boy Color, Namco, 2000).
The game was released only in Japan; every menu, dialogue line and battle term is translated here.
This repository holds the source text, build tools and patch notes - no game data.

- **Current release candidate:** RC2, 4 MiB VWF build
- **Optional addon:** faster text and battles, automatic running - [`docs/qol-addon.md`](docs/qol-addon.md)
- **Stable 2 MiB patch:** Beta42
- **Status and release notes:** [`docs/release-notes-rc2.md`](docs/release-notes-rc2.md)

**Just want to play?** Download a patch from [Releases](../../releases), or build one from your own dump with the
[build steps](#build-your-own-patched-rom) below.

**Found a bug?** [Report it](../../issues/new/choose) - untranslated text, typos, overflow or crashes. Attaching a
savestate helps most.

## Screenshots

All captures below are from the RC1 4 MiB VWF build, enlarged 3x from the Game Boy Color's 160x144 screen.
The full gallery is also in [`docs/screenshots/rc1/`](docs/screenshots/rc1/).

| | |
|:---:|:---:|
| ![Title screen](docs/screenshots/rc1/01_title.png)<br>**Title screen** - English subtitle box (`NARIKIRI DUNGEON`). | ![Name entry](docs/screenshots/rc1/02_name_entry.png)<br>**Name entry** - Latin keyboard storing ASCII names. |
| ![Story dialogue](docs/screenshots/rc1/03_story_vwf.png)<br>**Story dialogue** - VWF dialogue with portraits. | ![House dialogue](docs/screenshots/rc1/04_house_dialogue.png)<br>**House dialogue** - VWF text in the twins' house. |
| ![Olive Village](docs/screenshots/rc1/05_village_olive.png)<br>**Olive Village** - location banner and village map. | ![World map](docs/screenshots/rc1/06_world_map.png)<br>**World map** - `MY HOME` place banner. |
| ![Local map](docs/screenshots/rc1/07_local_map.png)<br>**Local map** - floor map with `NARI HSE`. | ![Pause menu](docs/screenshots/rc1/08_pause_menu.png)<br>**Pause menu** - party status and command labels. |
| ![Costume list](docs/screenshots/rc1/09_costume_list.png)<br>**Costume list** - `CHG`, `ON RM SEE`, costume names. | ![Costume entry](docs/screenshots/rc1/10_costume_info.png)<br>**Costume entry** - detail page with portrait and description. |
| ![Costume list after returning](docs/screenshots/rc1/14_costume_list_return.png)<br>**Costume list return** - name `KILU` and frame intact after the info page. | ![Witch Tower dungeon](docs/screenshots/rc1/11_tower_dungeon.png)<br>**Witch Tower** - dungeon dialogue. |
| ![Tool shop](docs/screenshots/rc1/12_shop_menu.png)<br>**Tool shop** - shop greeting. | ![Equipment page](docs/screenshots/rc1/13_shop_equip.png)<br>**Equipment page** - English slot labels, including the `ACCESS`/`NONE` fix. |
| ![Accessory preview](docs/screenshots/rc1/15_accessory_stats.png)<br>**Accessory preview** - `ATK`/`DEF`/`INT`/`AGI`, `GOT` count, item names and description. | |

**Battle vocabulary reference:** ![Battle vocabulary](docs/screenshots/35_battle_name_english.png) - battle name box and party panel (reference capture).

## Releases

| Release | ROM | ROM SHA-1 | Patch |
| --- | --- | --- | --- |
| **RC2** (current, 4 MiB VWF) | `build/topnd_en_rc2.gbc` | `ee912a3bb7e315d549818a24cfd2686afd9afa11` | `dist/Narikiri Dungeon GBC English RC2.bps` |
| RC1 (4 MiB VWF) | `build/topnd_en_rc1.gbc` | `4277beffbb331644c6acefbad482c8b7569bf6b9` | patch file unusable, see below |
| **Beta42** (stable, 2 MiB classic) | `build/topnd_en_beta42.gbc` | `CDC37A895A58987AFAA97723C5F7F1957B6A330A` | `dist/Narikiri Dungeon GBC English Beta42.ips` |

Patch details:

| | RC2 | Beta42 |
| --- | --- | --- |
| Patch SHA-1 | `77fa2699970f6724da393c54501defcc9ddbe35c` (197,124 B) | IPS `4055af21be215c048929b75d1c14d35e1b013863` |
| Applies to | 2 MiB Japanese dump, SHA-1 `ef322f4160ceebd8da67758ebd73225190af6d23` | same dump |
| Result | 4 MiB ROM, byte-identical to `build/topnd_en_rc2.gbc` | 2 MiB ROM, byte-identical to `build/topnd_en_beta42.gbc` |
| Format | BPS only - IPS cannot express a 2 MiB-to-4 MiB expansion | IPS |

- Apply `dist/Narikiri Dungeon GBC English RC2.bps` to a clean dump with a BPS patcher. The patch verifies both CRCs
  and expands the ROM to 4 MiB. The QOL addon, if wanted, is applied to the result.
- **The `.bps` files of RC1 and Beta1-Beta42 were written in a non-standard format and do not work in normal patchers**
  (D52). The Beta `.ips` files are not affected.
- For IPS-only tools or a smaller ROM, use `dist/Narikiri Dungeon GBC English Beta42.ips`.
- Keep a copy of your battery save before switching builds, and cold boot after patching.
- Do not share patched ROMs; only patches are distributed here.

## Status

| Area | Status |
| --- | --- |
| Story and dialogue | English translations for all extracted lines (4,394 translation rows plus expanded VWF passages) |
| Font and renderer | 4 MiB VWF build, 9,164 VWF pages, zero unsafe native pages, **0 fallback pages / 0 row overflows** |
| Expanded VWF bank | 318 long-form dialogue/lore entries, ending at bank `0x94` offset `0x729A` |
| Menus and UI | Title, pause, status, skills, equipment, items, party, tactics, formation, save/load, confirm, suspend, shop, name entry and maps |
| Change menu | English list and encyclopedia pages (`CHG`, `ON RM SEE`, `WEAR ESC`, `SKILLS`, `GOT`, `CP`, stats) |
| Battle vocabulary | 544 enemy/attack/magic/move names across 858 repointed records; English battle item panel |
| Glyph census | 95 census kana runs: 17 live English, **0 live Japanese**, 78 not drawn; 0 live Japanese runs outside |
| Verification | `tools/check.py` **49/49** including cold boot; RC2 BPS checked with a second, specification-based decoder |

### Changes in RC2

Full list in [`docs/release-notes-rc2.md`](docs/release-notes-rc2.md): 256 reviewed lines, corrected costume recipes,
English typed quiz answers, unclipped costume names, no kana marks on the keyboard, and a patch file in the real BPS
format.

### Changes in RC1

- Restored **22 long-form VWF lore/story passages** in `script/vwf_expanded_text.py`.
- Eliminated the last two VWF width-overflow pages (`00B8B5`, `00BA22`); context-selected pages are validated with
  the renderer's real word wrapping.
- Translation consistency/fidelity pass: Klarth/Klue mix-up, Kharlan/Yggdrasill spellings, split words, restored
  omitted numbers, and rewritten quartz/Puck line.
- Runtime glyph-run classification extended to title trade/printer, tool shop, battle item, costume, pause, name and
  map states; fixed hidden equipment-page `ACCESS`/`NONE` runs while preserving the order-panel `CUSTOM` label.
- **Costume-list return fixed natively (D44):** the row-14 blanking cave now returns with `RET`; the info page runs
  once, so the selected name, header frame and border tiles stay intact without the earlier shim or border workaround.
- **Equipment accessory preview completed (D45):** the stat labels `ATK`, `DEF`, `INT`, `AGI` and the `GOT` possession
  count replace the last Japanese runs on the accessory selection/preview screen; verified from the user's save for
  LASH and MINA.
- **Main build is now the VWF build (D46):** `tools/build.py` is the main entrypoint and emits the 4 MiB
  `build/topnd_en_vwf.gbc`; the 2 MiB classic builder moved to `tools/build_classic.py` (with `tools/build_vwf.py` kept
  as an alias). Snapshot, BPS, QA-route and boot-check defaults now follow the main VWF build.
- Gallery added under [`docs/screenshots/rc1/`](docs/screenshots/rc1/) and documented in
  [`docs/release-notes-rc1.md`](docs/release-notes-rc1.md).

### Known limitations

- The in-game memory-stone save screen and tailor/order panel lack reachable PyBoy checkpoints; their glyph runs are
  statically guarded in `tools/check.py`.
- Natural quest routes through save/reload, the concert, link trade/printer hardware, and natural Scout Orb
  acquisition/encounter counts remain open verification work.
- The Japanese series logo, copyright line and original cartridge header (`TOPNARIKIRIAN6J`) are kept as branding;
  only the subtitle box is translated.

### History

The previous 2 MiB releases were renumbered: old RC1-RC42 are now **Beta1-Beta42**, and the newest VWF candidate
(formerly cut as RC43) is **RC1** (D43). Beta33 was the stable baseline with safe screen rescues; earlier milestones
and review details are kept in [`docs/status.md`](docs/status.md),
[`docs/review-2026-11-11.md`](docs/review-2026-11-11.md) and
[`docs/review-2026-11-14.md`](docs/review-2026-11-14.md).

## What's here

| Path | What it is |
| --- | --- |
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tbl/narikiri.tbl` | Character table, generated from `tools/research/charmap_solved.py` (see `docs/re/text.md`). |
| `tools/` | Build chain (check, clean, release) plus `tools/research/` reverse-engineering probes. |
| `docs/re/` | Reverse-engineering notes: ROM layout, text engine, font/screen, emulator harness. |
| `docs/decisions.md`, `docs/status.md` | Rulings with reasons; progress log and open bugs. |
| `docs/release-notes-rc1.md` | RC1 status, verification, screenshots and known limitations. |
| `docs/release-notes-beta1.md` | What Beta1 contained, how it was verified, and its known issues. |
| `docs/review-2026-11-14.md` | Translation coverage review and outstanding verification work. |
| `docs/review-2026-11-11.md` | Historical review behind Beta16-Beta24 and later fixes. |
| `docs/screenshots/rc1/` | RC1 screenshot gallery (15 images). |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.claude/agents/` | Subagent types (translator, reviewer, visual QA, playtester). |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/minhnhattonthat/<repo>
cd <repo>

# Copy your dump to rom/Tales of Phantasia - Narikiri Dungeon (Japan).gbc
# 2,097,152 bytes, SHA-1 ef322f4160ceebd8da67758ebd73225190af6d23
python -X utf8 tools/check_rom.py

# Build the main 4 MiB VWF ROM (this also refreshes the 2 MiB classic base build/topnd_en.gbc)
python -X utf8 tools/build.py
# Optional: build only the 2 MiB classic base (for Beta42/structural checks)
python -X utf8 tools/build_classic.py

# Run the 49 checks (text, slots, boot, menus, title art, battle names, VWF, etc.)
python -X utf8 tools/check.py

# Snapshot RC2 (main 4 MiB VWF build) and write its patch
python -X utf8 tools/snapshot_build.py 2
python -X utf8 tools/make_bps.py --target build/topnd_en_rc2.gbc --out "dist/Narikiri Dungeon GBC English RC2.bps"

# Optional QOL addon patches for RC2
python -X utf8 tools/build_qol.py --source build/topnd_en_rc2.gbc --bps 2
```

Release snapshots are kept as `build/topnd_en_rcNN.gbc` for release candidates and `build/topnd_en_betaNN.gbc` for
historical Betas. The main rebuilt ROM is `build/topnd_en_vwf.gbc` (4 MiB VWF); `build/topnd_en.gbc` is the 2 MiB
classic base used as the VWF intermediate, by structural checks, and for historical Beta snapshots. `tools/build_vwf.py`
remains available as a compatibility alias for `tools/build.py`.

## Documentation

- [`docs/release-notes-rc1.md`](docs/release-notes-rc1.md) - RC1 project status and screenshot gallery
- [`docs/handoff.md`](docs/handoff.md) - current hashes, open coverage and how to continue
- [`docs/status.md`](docs/status.md) - detailed development log
- [`docs/glyph-census-runtime.md`](docs/glyph-census-runtime.md) - runtime glyph-run classification
- [`docs/decisions.md`](docs/decisions.md) - rulings with their reasons
- [`docs/handoff-battle-names.md`](docs/handoff-battle-names.md) - battle vocabulary detail
- [`docs/fonts.md`](docs/fonts.md) - fonts and licences

## Reference material

`ND1 Walkthrough.htm` (ThiagoSimoes, 2002) is a menu/term glossary used only to cross-check terminology - see
`docs/decisions.md` D2. Its prose is not reproduced here.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Namco's and is included only so the
translation can be checked against it. Tales of Phantasia: Narikiri Dungeon is (c) Namco / Bandai Namco Entertainment;
this project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
