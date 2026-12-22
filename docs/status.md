# Status

What is true now. Keep this page short. Some code comments name a section of `docs/status.md` from an old development log
that is no longer in the repository; the comment itself holds what still matters.

## Current build

| | |
| --- | --- |
| Release candidate | RC4, ROM SHA-1 `f6cb32a3a4a27b18d74d86a2fd26bec772651f23`; release notes are on the [releases page](../../../releases) |
| Addon | QOL and QOL Plus - [guide](qol-addon.md) |
| Checks | `tools/check.py` 53/53; dialogue audit 0 fallback pages, 0 row overflows |

`main` is the only development branch.

## New in RC4 (D56-D60)

- **The title screen is all English**: the artist's credit, and a logo drawn after the Super Famicom one. Tested in Game Boy
  Color and original Game Boy mode, with the slide-in, with the intro skipped, and on QOL Plus. The second screen with this logo (bank `0C`) was only drawn
  from its tiles, not reached in play.
- **Fixed: on the original Game Boy (not Color), RC3 shows stray dots over dialogue and crashes in the opening.** The text
  renderer shared memory with the game there (`docs/re/vwf.md`, "Renderer RAM"). Tested in that mode: the opening up to the
  pet's naming, 30 button timings, the first 40 pages against colour mode, a battle and its item menu, also on QOL Plus.
- **Fixed: the QOL addons used the Color's speed switch in battle on any console**; an original Game Boy would freeze there.
- **Names are spelled out**: item and skill lists show full names (`Demon Sword`, `Stubborn Badge`), and so do costumes
  (`Fire Swordsman`), monsters (`Needle Shell`) and battle messages (`Attack up`). The battle message box fits its text.
- **Fixed: battle messages with a name** ran together in RC3 (`APPLE GELSTOLE`), and small letters in them came out as kana
  after D57. Now `Apple Gel Stolen!`. Also a stray letter between `Wear` and `Back`, from D57.
- Tested with the longest names forced into every list, header, popup, the printer page and the enemy panel; a status
  message and a stolen item forced in battle; the battle menus on QOL Plus.
- **Menus, labels, names, descriptions and battle text use the small font too**, in upper and lower case, with longer words
  where there is room (`Equip`, `Accessories`, `Story items`). Names of characters show as `Kilu`; the ROM stores `KILU`.
- **Fixed: the form `ACTOR` read `ACTORMEL`** in earlier releases: the girl's default name was stored over its end mark.
- Tested in the emulator: all 28 menu pages by forcing them open (pages 25-28 show no text that way, so they are unseen), a battle's
  item menus, the place banner with three names, kana names from a Japanese save, item, shop, costume and order-log pages on
  QOL Plus.
- **Dialogue is in upper and lower case**, with apostrophes in the redirected lines. Names inserted into it follow the same
  rule (`The girl is Mel...`).
- Names from Japanese saves still show their kana in dialogue; tested with three of the 27 shared codes, the rest by check.
- Line 2 of a page no longer starts with a stray space when line 1 is full.
- Tested: 143 pages from the whole script, the opening and house scenes, 200 button timings, five menu and battle routes,
  and the opening on QOL and QOL Plus.

## Fixed in RC3 (D55)

- **Names missing or wrong in redirected dialogue.** At `09C215`, RC2 showed `DIO AND MY HOME` for `DIO AND MEL.` in 12 of
  200 button timings; RC3 is right in 200 of 200. The dialogue banks lacked their own number in the first byte.
- The comma in dialogue looked like a full stop: its tail was cut off.
- The blank third column of the name keyboard still typed small kana and a comma. It types spaces now.

## To do

- `.bps` files made before RC2 are not standard BPS (D52). Do not hand them out; withdraw any that were.
- `docs/forum-post.md` still needs download links. Its screenshots, and the README's, are from RC1
  except the title and the story dialogue.

## Not verified

- A full playthrough; real hardware; boss battles with the QOL addon.
- The floor-item name in a dungeon menu, which moved up one pixel with the dialogue text in RC3, has not been seen on screen.
- Tailor orders with materials, link trade with a partner, printer errors, the Tower of Druaga pages and the battle result
  screen in the small font. `check.py` proves their labels and text statically. A battle on QOL Plus.
- Quest routes through save and reload, the concert, and natural Scout Orb encounters.

## Tooling gap

`tools/research/modified_texts.py` does not know the writes of `costume_names.py` and `quiz_answers.py`, so it reports 737
unexplained bytes.
