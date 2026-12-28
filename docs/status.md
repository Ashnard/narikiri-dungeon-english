# Status

What is true now. Keep this page short. Some code comments name a section of `docs/status.md` from an old development log
that is no longer in the repository; the comment itself holds what still matters.

## Current build

| | |
| --- | --- |
| Local release candidate | RC8 snapshot `build/topnd_en_rc8.gbc`, ROM SHA-1 `0442e2728b95c12a9e871768c64883ffe9003f8a`. Patch `dist/Narikiri Dungeon GBC English RC8.bps` (327,399 B, SHA-1 `84dc3eafa2f45546e6543c0f3af4871e023123e7`). |
| Addon | QOL and QOL Plus for RC8 - [guide](qol-addon.md) |
| Checks | 58/58 passed. No dialogue fallback pages or row overflows. No silent frames in the six-page audio probe. |

`main` is the only development branch.

## Pre-RC9 review

The [map text audit](re/pre-rc9-review.md) found 53 entries in five banks. All 53 are translated in the
working builds. The main build SHA-1 is `3b3eb3da9cbcdec95aad5c66cc6eaeb15153a0ae`. All 60 checks pass.
PyBoy verified 86 dialogue pages and 27 fixed-label uploads on VWF, QOL and QOL Plus before the
credits change. All three now include the English children's opening. PyBoy verified all 16 standard
and 17 alternate cards in each rebuilt ROM. No RC9 snapshot yet.

## Local fixes since RC8 for [issue 2](https://github.com/Ashnard/narikiri-dungeon-english/issues/2)

RC7 and RC8 share all four causes. The working builds for base, QOL and QOL Plus pass the PyBoy
pixel checks in `tools/research/issue2_qa.py`. Run it after building both main and addons. It uses
`tests/costume-menu-bug/test_save.sav` from the parent workspace for cold boots, calls the menu routines
with staged lists, and feeds the entrance pointer to `work/vwf/control_prefix_entry.state` in the dialogue
dispatcher. Screens are under `work/qa/issue2/`. This tests rendering without walking to Water Cave.

- **Water Cave**. Extraction now includes the run at `0x87CED` and skips its 26-byte data prefix.
  The redirect at `0x87D07` displays Water Cave and Entrance on separate lines.
- **Cloth Change**. `0x21C6E` starts six list names at tile `58`. The bank 9 lookup at `0x27AE0` returns
  a nine-tile field even though the row maps eight. The header avoids `58–8D` so Scholar in slot six
  leaves Wear, On, Off and Book intact.
- **Cloth Making**. The price loop at `0x30B89` retains its dot at `AB`. The costume list keeps `DA` too.
- **Make/Back**. Fixed labels avoid the material and preview tiles through `89`. The Fire Mage
  preview now preserves Make, and returning restores Make what? and dotted prices.

## New in RC8

The English and terminology reviews changed 163 redirected dialogue entries compared with RC7, including 91 explicit
rewrites. See [the glossary](../glossary.md) for spelling decisions. Request 24 now names the Tycoon, the Tower
uses Ki, and the personality tutorial distinguishes Allure from Charming and Maiden from the Gal costume.
The compact bars use Open, Fun, Keen, Play, Care and Pal for Honest, Funny, Curious, Playful, Caring and Friendly.

- **Fixed the questions the first RC8 pass left open.** House directions now read `Head up to reach Martel's room` and
  `Head down to leave the house`; the personality tutorial reads `Fighting as a Healer raises Kind for boys and Caring
  for girls` and `Fighting as a Magician raises Dark for boys and Mean for girls`; the escape result label is `Fled`
  (was `Duel`); and the floating miss graphic is redrawn in English (`tools/packed_labels.py`, BG tiles `0x11`/`0x12`),
  fixing issue #1. Screenshot: [10_miss.png](screenshots/rc8/10_miss.png).
- The main patch and both addons round-trip to their respective ROMs. All three builds booted in PyBoy. The 22-page
  opening is tile-identical on RC8, QOL and QOL Plus and in original Game Boy mode; the eight QA routes have 18
  non-battle checkpoints pixel-identical to RC8. On both addons the Arche battle ran to its end with the item menu
  opened on the way and the CPU returned to normal speed; QOL Plus doubled the rewards (200 EXP, 28 CP, 152 GALD
  against 100, 18, 76) and the encounter roll (36 to 72 steps). On original Game Boy a battle also finishes on both
  addons. These are targeted tests, not a full playthrough.

## New in RC7

- **Music no longer pauses between dialogue boxes.** RC6's VWF hooks selected the renderer's WRAM bank 2 before
  disabling interrupts, and re-enabled interrupts (`EI`) while bank 2 was still mapped; the page flush held `DI` long
  enough that its pending VBlank nearly always entered the sound driver with bank 2 mapped. The driver read bank-2
  zeros for its state, wrote `NR51=0`, and audio went silent for 1-8 frames at every page advance. The dispatch now
  masks interrupts before selecting bank 2 and restores bank 1 before every `EI` (`tools/check.py` guard
  `t_vwf_wram_bank_order`, 57/57). Verified with `tools/research/audio_gap_probe.py`: RC7 0 silent frames, RC6 25
  silent frames across six page transitions. RC7 snapshots, the BPS patches and both addons are built and verified
  byte-identical (`make_bps.py --check`); the RC6 snapshot and dist patches remain the old bytes.

## New in RC6 (D63 to D68)

- **Script rewrite, opening and main story**: translated in full in `script/vwf_mixed_text.py`: Norn, the Time Warriors, the Dhaos war,
  the twelve spirits, the lands beyond, the Chaos Cave, Dios and Meltia, and the doors, signs and prompts of every dungeon.
- **Home scenes**: the children's questions and your answers after a dungeon, the books, the frog and the furniture at home.
- **Side quests and townspeople**: 1,300 lines in `script/vwf_side_text.py`, which also serve their copies in other scenes (D65).
  With this no story line is shortened to fit its slot, except a few receipts that are cut inside a control code (`X RECEIVED`).
- **The card after the opening credits** ("And then... thirteen years went by...") was a Japanese picture in every earlier release.
- **Fixed: the menu cursor disappeared after the Status page** (D67). The page now also shows its own cursor, as in Japanese.
- **QOL and QOL Plus are calmer** (D68): battles 1.8 times normal speed instead of 2.5, text 53 letters per second instead of 71.
- The redirect table now fills two banks (`0x92`, `0xAF`).
- **Fixed: the width check counted a double space as one**, so a choice line could pass and still overlap or lose a letter.
- **Fixed: last pages that vanished before they could be read.** 466 lines had lost the button wait that ends them in Japanese (D64).
- The redirect lookup only searches the records of the current bank, so the longer table does not slow the text down.
- Tested: all new pages (1,394 of the main story, 472 of the home scenes, 4,039 of the side quests and townspeople) drawn in the game, through one scene that was made to show them. Played for real:
  New Game up to naming the pet, in colour and original Game Boy mode; walks in Olive Village, at home, in the Witch Tower and in
  Valhalla; the battle against Arche to its end on RC6, QOL and QOL Plus. Most new pages have not been seen in their own scenes.
- **Wrong meanings fixed**: the quiz choice `No way` (now `Can't be helped`), the shy tailor who `lent` her shop corner, and who
  tells Silver about the device.

## New in RC5 (D61, D62)

- **New fonts**: bold in menus, names and battle text, light in dialogue. Some names and labels changed to fit; the lists are in
  `script/menu_name_list.py` and `script/menu_labels.py`. Twelve dialogue pages were reworded or split.
- **Fixed: words cut in two in costume and personality descriptions** (`Lively tomboy ne / eds to calm?`), and the end of the
  previous personality description staying on the status page. Both faults are in RC4.
- Personality names on the status page use the dialogue's words (`Honest`, `Curious`, `Friendly`).
- Tested in the emulator: every menu page, shop, status, equipment, costume book and costume change, also with the longest names
  forced in; 143 dialogue pages; the opening in original Game Boy mode.
- Tested on QOL and QOL Plus: whole battles against Arche and three kinds of random enemies, won and lost, with the item menu, the
  results and the return to the field; the CPU speed goes back to normal; 270 menu page visits with random buttons.
- Not seen: the result page of the opening's personality test in its real scene, and the pages listed under "Not verified".
- **The words over the party after a battle are English** (D62): `LEVEL UP!`, `NEW SKILL!`, `CLASS MASTER`. The first was seen after
  won battles, also in original Game Boy mode; the other two were forced on the same screen.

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

## Not verified

- A full playthrough; real hardware; boss battles with the QOL addon.
- The floor-item name in a dungeon menu, which moved up one pixel with the dialogue text in RC3, has not been seen on screen.
- Tailor orders with materials, link trade with a partner, printer errors, the Tower of Druaga pages and the battle result
  screen in the small font. `check.py` proves their labels and text statically.
- Quest routes through save and reload, the concert, and natural Scout Orb encounters.

## Tooling gap

`tools/research/modified_texts.py` does not know the writes of `costume_names.py` and `quiz_answers.py`, so it reports 737
unexplained bytes.
