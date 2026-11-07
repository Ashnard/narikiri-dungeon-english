# Tales of Phantasia: Narikiri Dungeon (GBC) English translation

Unofficial English fan translation of **Tales of Phantasia: Narikiri Dungeon** (Game Boy Color, Namco, 2000): the
source text and tools that build the patch. Japan-only release; the English game never existed, so every menu and
line is a translation.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

_**Translated:** every dialogue line, the nine pause-menu screens, the title, the name screen, the battle
vocabulary and the narikiri change menu are English. Beta12 fixes the **personality prompt wrap** (`WHAT IS` /
`PERSONALITY?`); the beta9 `ss3` lock did not reproduce from the battery save and was a stale savestate. Beta11 fixes the **girl-face page copy**: the pause/status/event
font page pulled a two-byte-shifted face from `0x7E30`; a hook now copies the correct face at `0x7EF0` and the original
font tail from `0x7E70`. Beta10 fixed the item menu's empty-list line (`なにもありません` -> `NOTHING`); beta9 fixed the
beta8 playtest's personality message and `<ITEM>` title and applied the Aselia-wiki names. What is left is verification
plus the skill popup's party-name tiles (needs a save with a registered skill), the costume encyclopedia's description
line, the status page's HUNT **form icon** (still a magenta silhouette; the JP dump has it too), and the MARTEL page lock
(beta11 no longer loops at `0x24CA`, but still hangs in WRAM at `0xC6AA`). A fresh battle is still wanted for the
non-magic battle names (see `docs/handoff-battle-names.md`)._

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

Play the current build as `build/topnd_en_beta12.gbc` (SHA-1 `07B86A97CD3B5F8E3D64B7D94894213DD61050AA`), or apply
`dist/topnd_en_beta12.ips` to your own dump. Open work and how to continue: **`docs/handoff.md`**; the battle-name work
and what still needs a fresh battle: **`docs/handoff-battle-names.md`**; detailed log: `docs/status.md`.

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
python -X utf8 tools/check.py                         # 14 guards: text, slots, boot, menus, title art, battle names, name keys
python -X utf8 tools/make_ips.py --out dist/topnd_en_beta12.ips   # verified by applying it back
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
