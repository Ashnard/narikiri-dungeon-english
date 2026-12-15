# Narikiri Dungeon GBC English

Unofficial English fan translation of **Tales of Phantasia: Narikiri Dungeon** (Game Boy Color, Namco, 2000): the
source text and tools that build the patch. Japan-only release; the English game never existed, so every menu and
line is a translation. The current release candidate is **RC1**, cut from the 4 MiB VWF build with the translated
dialogue, menus, battle vocabulary, name/lore import checks, and the latest December 15 wording and UI fixes; the
2 MiB stable patch remains Beta42. Project status and screenshots:
[`docs/release-notes-rc1.md`](docs/release-notes-rc1.md).

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Current status

**Current production translation build / release candidate 1 (RC1):** `build/topnd_en_rc1.gbc` (also
`build/topnd_en_vwf.gbc`), a 4 MiB VWF ROM rebuilt from the Japanese source, SHA-1
`6a9f4a56fa7d68e5ab362eac9fa804ed61a1dff0`, shipped as
`dist/Narikiri Dungeon GBC English RC1.bps` (SHA-1 `33a9b95d5c7cf804ad843333623762402d21ed87`, identical bytes to
`dist/Narikiri-Dungeon-English-VWF-2026-12-15.bps`). The latest build passes all 47 checks, including a
cold boot, and has advanced through the prologue, Witch Tower spirit trial, reward, personality results, first time gate and house tutorial with gbemu-cli.
The December 15 pass fixes name and spelling inconsistencies, split words, two omitted numbers and the Klue/Klarth
mix-up, expands twenty-two remaining lore/story passages in the VWF bank, fixes two equipment-page runs found by the new
runtime glyph-run classification ([`docs/glyph-census-runtime.md`](docs/glyph-census-runtime.md)), and removes the
last two VWF width-overflow fallbacks (zero native fallbacks/overflows). See
[`docs/release-notes-rc1.md`](docs/release-notes-rc1.md) for project status and a screenshot gallery,
[`docs/status.md`](docs/status.md) and [`docs/handoff.md`](docs/handoff.md).

**Latest stable 2 MiB patch:** Beta42 (`build/topnd_en_beta42.gbc`, SHA-1
`CDC37A895A58987AFAA97723C5F7F1957B6A330A`), shipped as
`dist/Narikiri Dungeon GBC English Beta42.bps` and `.ips`. Its 47 guards pass, including cold boot. Beta42 includes
the translated dialogue and major screens, battle vocabulary, map and costume names, the six Chaos Cave trial-room
labels, the failed-trial message, the December 15 wording/UI fixes, and the equipment-page ACCESS/NONE fix.

## Historical Beta33 status (superseded)

_**Beta33 (stable baseline + safe rescues):** every dialogue line, the nine pause-menu screens, the title, the name screen, the battle
vocabulary and the narikiri change menu are English. The 2026-11-11 review closed the **duplicate-text** hole
(46 strings the prose gate skipped), translated the **27 post-game dungeon banners**, added the remaining unique
bank 26/27/28 prose, and reflowed **all 52 truncated costume-form descriptions** to two lines (the encyclopedia now
has 0 truncated entries). Names are consistent: **KLARTH** (KLART only where the slot forces it), **MIDGARD**,
ARKADINA, ARISA, ALBANE, BIRIRIN. The battle item panel's 8-cell effect labels keep their two-line layout
(`HP` / `HEALED`, `TP` / `HEALED`, …), so they no longer run under the item list. Corpus 4,404 rows;
`check.py` 32/32. The last four UI labels (`B ONLY`/`G ONLY`, `CUSTOM`, `NOTHING`, `FLOOR`) are English,
the battle item panel's stale `LTPHE` header row is gone, the six Chaos Cave trial rooms are named,
row 14 is blanked, the costume-info `x` grid is fixed, the costume-info return no longer draws kana
over the list header (the selected-name area is blank until the map refresh), the status page's
labels/cursor are fixed, and the status glyph list no longer overwrites the pause menu's party-name
tiles. This keeps Beta24's menu navigation; the Beta26 list caves and every attempted B-return/copy cave
are excluded, so the recent navigation regressions cannot occur. `tools/qa_routes.py` drives the pause,
items and battle-item screens headlessly. Known issues still open: the five rows that
keep a long term because their surrounding words would have to change, the costume encyclopedia's stale row 14,
and a short list of glyph-run candidates that still need a screen check (the Druaga `なにもありません` copy,
`BOY ONLY` / `GIRL ONLY`, the order-made label and the floor label; the item-panel `なにもありません` and the
equipment page's `NO EQUIP` now draw English). See `docs/review-2026-11-11.md` for the full review and
`docs/status.md` for the log._

## Historical status by area (Beta33; superseded)

| Part | Status |
|---|---|
| Character table | **Solved** - `tbl/narikiri.tbl`, self-tested against the game's own strings |
| Story and dialogue | **Translated** - 4001 strings, 0 left; `tools/check.py` green |
| Menus and UI screens | **English** - title start menu, status, skills, equipment, items, formation, tactics, save-file/load screen, in-game save, the in-game confirm box (`Y`/`N`) and the suspend message |
| Narikiri change menu | **List and detail pages English** (`CHG`, `ON RM SEE`, `WEAR ESC`, `SKILLS`, `CP`, `ATK DEF INT AGI`); the SEE encyclopedia's description line still needs a pass. The item menu's possession count now reads `GOT` |
| Names and lore terms | **Cross-checked with the Aselia wiki** (D20): Bandi, Palace Sedam/Gudora, Yggdrasill, Magitech; `KLUE` stays the 4-character display for Couleur and `CLESS` the official Tales spelling |
| Title screen | **Subtitle box translated** (`NARIKIRI DUNGEON`), redrawn in the game's own tile format; the series logo and `©藤島康介` are kept as branding (D16) |
| Name entry | **Latin keyboard that stores ASCII** - `A-Z 0-9 space , . ! ? - : / ( )`, with `MODE` and `DONE`; both keyboard pages draw the same keys |
| Battle vocabulary | **Translated** - 544 enemy / attack / magic / move names (858 pointer records) relocated to free bank space and repointed; magic names seen on screen, the other tables decode-checked (`docs/handoff-battle-names.md`) |
| Songs, voiced lines, credits roll | Credits are already English ASCII in the JP ROM |

**Note for translators:** the game's font is uppercase only - there are no lowercase glyphs.

Play RC1: apply `dist/Narikiri Dungeon GBC English RC1.bps` (or the identical
`dist/Narikiri-Dungeon-English-VWF-2026-12-15.bps`) to your own 2 MB dump (a BPS patcher or web applier; the patch
carries source and target CRCs and checks both, producing the 4 MiB ROM). RC1 is BPS-only because IPS cannot
describe the 2 MiB-to-4 MiB expansion. For the 2 MiB stable build, use
`dist/Narikiri Dungeon GBC English Beta42.bps` or the matching `.ips` for IPS-only tools. Release snapshots are kept
as `build/topnd_en_rcNN.gbc` for release candidates and `build/topnd_en_betaNN.gbc` for historical Betas; the rebuilt
latest is `build/topnd_en.gbc` (2 MiB) and `build/topnd_en_vwf.gbc` (4 MiB).
Open work and how to continue: **`docs/handoff.md`**; battle-name detail: **`docs/handoff-battle-names.md`**;
coverage audit: **`docs/review-2026-11-14.md`**; detailed log: `docs/status.md`.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tbl/narikiri.tbl` | Character table, generated from `tools/research/charmap_solved.py` (solved - see `docs/re/text.md`). |
| `tools/` | Build chain (check, clean, release) plus `tools/research/` probes used to reverse-engineer the game. |
| `docs/re/` | Reverse-engineering notes: ROM layout, text engine, font/screen, headless emulator harness. |
| `docs/decisions.md`, `docs/status.md` | Rulings with their reasons; current progress and open bugs. |
| `docs/fonts.md` | Fonts used and their licences. |
| `docs/review-2026-11-14.md` | Current translation coverage review and outstanding verification work. |
| `docs/review-2026-11-11.md` | Historical review behind Beta16-Beta24 and subsequent fixes. |
| `docs/release-notes-rc1.md` | RC1 project status, changes, verification, screenshot gallery and known limitations. |
| `docs/release-notes-beta1.md` | What Beta1 contained, how it was verified, and its known issues. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.claude/agents/` | Subagent types (translator, reviewer, visual QA, playtester) with only the tools each needs. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/minhnhattonthat/<repo>
cd <repo>
# copy your dump to: rom/Tales of Phantasia - Narikiri Dungeon (Japan).gbc
#   (2097152 bytes, SHA-1 ef322f4160ceebd8da67758ebd73225190af6d23; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/check_rom.py                     # verifies the dump
python -X utf8 tools/build.py                         # -> build/topnd_en.gbc
python -X utf8 tools/build_vwf.py                     # -> build/topnd_en_vwf.gbc (4 MiB VWF build)
python -X utf8 tools/check.py                         # 47 guards: text, slots, boot, menus, title art, battle names, name keys, VWF checks
python -X utf8 tools/snapshot_build.py 1 --source build/topnd_en_vwf.gbc  # -> build/topnd_en_rc1.gbc (4 MiB VWF snapshot)
python -X utf8 tools/make_bps.py --target build/topnd_en_rc1.gbc --out "dist/Narikiri Dungeon GBC English RC1.bps"
python -X utf8 tools/snapshot_build.py 42 --label beta  # -> build/topnd_en_beta42.gbc (2 MiB stable snapshot)
python -X utf8 tools/make_bps.py --target build/topnd_en_beta42.gbc --out "dist/Narikiri Dungeon GBC English Beta42.bps"
python -X utf8 tools/make_bps.py --target build/topnd_en_vwf.gbc --out "dist/Narikiri-Dungeon-English-VWF-2026-12-15.bps"
```

## Reference material

`ND1 Walkthrough.htm` (ThiagoSimoes, 2002) is a menu/term glossary used only to cross-check terminology - see
`docs/decisions.md` D2. Its prose is not reproduced here.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Namco's and is included only so
the translation can be checked against it. Tales of Phantasia: Narikiri Dungeon is (c) Namco / Bandai Namco
Entertainment; this project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
