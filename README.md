# Tales of Phantasia: Narikiri Dungeon - English translation

An unofficial English translation of the 2000 Game Boy Color RPG that never left Japan. Story, menus, items, battles and
the quiz are all in English, with two fonts drawn for it: a bold one for menus and a light one for dialogue.

**[Download and release notes](../../releases)** | [How to patch](#how-to-patch) | [Report a bug](../../issues/new/choose)

| | | |
|:---:|:---:|:---:|
| ![Title screen](docs/screenshots/rc7/01_title.png) | ![Story dialogue](docs/screenshots/rc7/02_story.png) | ![Olive Village](docs/screenshots/rc7/03_village.png) |
| ![World map](docs/screenshots/rc7/04_world_map.png) | ![Battle against Arche](docs/screenshots/rc7/05_battle.png) | ![Status page](docs/screenshots/rc7/06_status.png) |
| ![Costume book](docs/screenshots/rc7/07_costume_book.png) | ![Costume shop](docs/screenshots/rc7/08_shop.png) | ![Witch Tower](docs/screenshots/rc7/09_witch_tower.png) |

## How to patch

You need your own dump of the Japanese game (2 MiB `.gbc`) and a patcher that supports BPS, such as
[Flips](https://github.com/Alcaro/Flips).

1. Download `Narikiri Dungeon GBC English RC7.bps` from [Releases](../../releases).
2. In Flips, choose **Apply Patch**, pick the `.bps` file, then your Japanese ROM.
3. Start the new 4 MiB ROM from a cold boot. Existing battery saves should carry over, but back them up first; do not
   load savestates made on another version.

| File | SHA-1 |
| --- | --- |
| Japanese ROM (input) | `ef322f4160ceebd8da67758ebd73225190af6d23` |
| English RC7 (result) | `75cf839ed3c8ecd741ea0fcdbe1482ad74602fdb` |

If the patcher rejects your ROM, it is a different or modified dump. Patches from RC1 or the Betas do not work in normal
patchers; use RC7.

### Optional: quality-of-life addon

Apply **one** of these to the English RC7 ROM, in the same way:

| Addon | What it does |
| --- | --- |
| **QOL** | Faster text and battles, about twice normal speed (hold START to slow a battle down), running by default (hold A to walk) |
| **QOL Plus** | The same, plus half the random encounters and double EXP, CP and GALD from enemies |

Details and checksums: [QOL addon](docs/qol-addon.md).

## Good to know

- This is a release candidate. It has not had a full playthrough or a test on real hardware yet, so
  [bug reports](../../issues/new/choose) are welcome; a savestate helps most.
- RC3 crashes in the opening on an original Game Boy, or an emulator set to that. RC4 and later are fixed.
- RC6 pauses the music briefly at every dialogue page; RC7 fixes it.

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
