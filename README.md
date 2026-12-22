# Tales of Phantasia: Narikiri Dungeon - English translation

An unofficial English translation of the 2000 Game Boy Color RPG that never left Japan. Story, menus, items, battles and
the quiz are all in English, with a proportional font for the dialogue.

**[Download the patch](../../releases)** | [How to patch](#how-to-patch) | [Release notes](docs/release-notes-rc2.md) |
[Report a bug](../../issues/new/choose)

| | | |
|:---:|:---:|:---:|
| ![Title screen](docs/screenshots/rc1/01_title.png) | ![Story dialogue](docs/screenshots/rc1/03_story_vwf.png) | ![Olive Village](docs/screenshots/rc1/05_village_olive.png) |
| ![World map](docs/screenshots/rc1/06_world_map.png) | ![Pause menu](docs/screenshots/rc1/08_pause_menu.png) | ![Costume page](docs/screenshots/rc1/10_costume_info.png) |
| ![Shop](docs/screenshots/rc1/12_shop_menu.png) | ![Witch Tower](docs/screenshots/rc1/11_tower_dungeon.png) | ![Accessory stats](docs/screenshots/rc1/15_accessory_stats.png) |

## How to patch

You need your own dump of the Japanese game (2 MiB `.gbc`) and a patcher that supports BPS, such as
[Flips](https://github.com/Alcaro/Flips).

1. Download `Narikiri Dungeon GBC English RC2.bps` from [Releases](../../releases).
2. In Flips, choose **Apply Patch**, pick the `.bps` file, then your Japanese ROM.
3. Start the new 4 MiB ROM from a cold boot. Existing battery saves should carry over, but back them up first; do not
   load savestates made on another version.

| File | SHA-1 |
| --- | --- |
| Japanese ROM (input) | `ef322f4160ceebd8da67758ebd73225190af6d23` |
| English RC2 (result) | `ee912a3bb7e315d549818a24cfd2686afd9afa11` |

If the patcher rejects your ROM, it is a different or modified dump. Patches from RC1 or the Betas do not work in normal
patchers; use RC2.

### Optional: quality-of-life addon

Apply **one** of these to the English RC2 ROM, in the same way:

| Addon | What it does |
| --- | --- |
| **QOL** | Fast text, fast battles (hold START to slow down), running by default (hold A to walk) |
| **QOL Plus** | The same, plus half the random encounters and double EXP, CP and GALD from enemies |

Details and checksums: [QOL addon](docs/qol-addon.md).

## Good to know

- This is a release candidate. It has not had a full playthrough or a test on real hardware yet, so
  [bug reports](../../issues/new/choose) are welcome; a savestate helps most.
- The series logo and copyright line stay in Japanese on purpose.

## For contributors

[Build from source](docs/building.md) | [Project status](docs/status.md) | [Glossary](glossary.md) |
[Reverse-engineering notes](docs/re/README.md)

## Credits and licence

Tools and English text are under the [MIT licence](LICENSE). Built on the fan-translation template by minhnhattonthat.
Dialogue font: Pixuf by erytau (CC0). The translation was made with extensive AI assistance; corrections are very welcome.

Tales of Phantasia: Narikiri Dungeon is (c) Namco / Bandai Namco Entertainment, and the Japanese text in `script/` is
theirs, included only for checking the translation. This project is not affiliated with them. Please do not share patched
ROMs.
