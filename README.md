# Tales of Phantasia: Narikiri Dungeon - English translation

An unofficial English translation of the 2000 Game Boy Color RPG that never left Japan. Story, menus, items, battles and
the quiz are all in English, with two fonts drawn for it: a bold one for menus and a light one for dialogue.

**[Download and release notes](../../releases)** | [How to patch](#how-to-patch) | [Report a bug](../../issues/new/choose)

| | | |
|:---:|:---:|:---:|
| ![Title screen](docs/screenshots/rc8/01_title.png) | ![Story dialogue](docs/screenshots/rc8/02_story.png) | ![Olive Village](docs/screenshots/rc8/03_village.png) |
| ![World map](docs/screenshots/rc8/04_world_map.png) | ![Battle against Arche](docs/screenshots/rc8/05_battle.png) | ![Status page](docs/screenshots/rc8/06_status.png) |
| ![Costume book](docs/screenshots/rc8/07_costume_book.png) | ![Costume shop](docs/screenshots/rc8/08_shop.png) | ![Witch Tower](docs/screenshots/rc8/09_witch_tower.png) |

## How to patch

You need your own dump of the Japanese game (2 MiB `.gbc`) and a patcher that supports BPS, such as
[Flips](https://github.com/Alcaro/Flips).

1. Download `Narikiri Dungeon GBC English RC9.bps` from [Releases](../../releases).
2. In Flips, choose **Apply Patch**, pick the `.bps` file, then your Japanese ROM.
3. Start the new 4 MiB ROM from a cold boot. Existing battery saves should carry over, but back them up first; do not
   load savestates made on another version.

| File | SHA-1 |
| --- | --- |
| Japanese ROM (input) | `ef322f4160ceebd8da67758ebd73225190af6d23` |
| English RC9 (result) | `3b3eb3da9cbcdec95aad5c66cc6eaeb15153a0ae` |

If the patcher rejects your ROM, it is a different or modified dump. Patches from RC1 or the Betas do not work in normal
patchers; use RC9.

### Optional: quality-of-life addon

Apply **one** of these to the English RC9 ROM, in the same way:

| Addon | What it does |
| --- | --- |
| **QOL** | Text about twice as fast, battles about 1.8 times as fast (hold START to slow a battle down), running by default (hold A to walk) |
| **QOL Plus** | The same, plus half the random encounters and double EXP, CP and GALD from enemies |

Details and checksums: [QOL addon](docs/qol-addon.md).

## Good to know

- This is a release candidate. It has not had a full playthrough or a test on real hardware yet, so
  [bug reports](../../issues/new/choose) are welcome; a savestate helps most.
- RC3 crashes in the opening on an original Game Boy, or an emulator set to that. RC4 and later are fixed.
- RC6 pauses the music briefly at every dialogue page; RC7 fixes it.
- RC8 fixes the untranslated `Miss` message in battle (issue #1), the `Fled` battle result, and several dialogue lines and labels.
- [RC9](docs/releases/rc9.md) fixes the Water Cave entrance and costume menus (issue #2), translates 53 more map
  messages and adds English credits to the alternate opening.

## For contributors

[Build from source](docs/building.md) | [Project status](docs/status.md) | [Glossary](glossary.md) |
[Reverse-engineering notes](docs/re/README.md)

## Credits and licence

Tools and English text are under the [MIT licence](LICENSE). Built on the fan-translation template by minhnhattonthat.
RC1 to RC4 use the font Pixuf by erytau (CC0); RC5 and later have their own. The translation was made with extensive AI assistance;
corrections are very welcome.

Tales of Phantasia: Narikiri Dungeon is (c) Namco / Bandai Namco Entertainment, and the Japanese text in `script/` is
theirs, included only for checking the translation. This project is not affiliated with them. Please do not share patched
ROMs.
