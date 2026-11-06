# Tales of Phantasia: Narikiri Dungeon (GBC) English translation

Unofficial English fan translation of **Tales of Phantasia: Narikiri Dungeon** (Game Boy Color, Namco, 2000): the
source text and tools that build the patch. Japan-only release; the English game never existed, so every menu and
line is a translation.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

_Phase 4 - a working build exists and every dialogue string is translated. The menus and UI are the remaining gap._

| Part | Status |
|---|---|
| Character table | **Solved** - `tbl/narikiri.tbl`, self-tested against the game's own strings |
| Story and dialogue | **Translated** - 4001 strings, 0 left; `tools/check.py` green |
| Menus and UI screens | **Seven screens done** - title, status, skills, equipment, items, formation, tactics. Remaining: yes/no prompt, save prompt, name entry, status-detail leftovers - see `docs/handoff.md` |
| Title screen, logos, graphics with text | Analysed (flat tile image); not translated |
| Name entry | Not translated yet (kana keyboard) |
| Songs, voiced lines, credits roll | Credits are already English ASCII in the JP ROM |

**Note for translators:** the game's font is uppercase only - there are no lowercase glyphs.

Play the current build as `build/topnd_en_beta2.gbc` (SHA-1 `962B68F5C6B6FDE8F98F9089E9DF95893F142D69`).
Open work and how to continue: **`docs/handoff.md`**; detailed log: `docs/status.md`.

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
python -X utf8 tools/build.py                         # -> build/<game>_en.gbc  (arrives in phase 3)
python -X utf8 tools/check.py                         # tests + text lint        (arrives in phase 3)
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
