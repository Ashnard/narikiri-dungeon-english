# Status

What is true now. Keep this page short. Some code comments name a section of `docs/status.md` from an old development log
that is no longer in the repository; the comment itself holds what still matters.

## Current build

| | |
| --- | --- |
| Release candidate | RC3, ROM SHA-1 `5e0e4e4f3189f7ff17af018fc347da7e857feaaf`; release notes are on the [releases page](../../../releases) |
| Addon | QOL and QOL Plus - [guide](qol-addon.md) |
| Checks | `tools/check.py` 51/51; dialogue audit 0 fallback pages, 0 row overflows |

`main` is the only development branch.

## Since RC3, not released (D56)

- **Dialogue is in upper and lower case**, with apostrophes in the redirected lines. Menus, the name screen, item and skill
  names, and names or labels inserted into dialogue stay in capitals (`The girl is MEL...`).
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
- `docs/forum-post.md` still needs download links. Its screenshots, and the README's, are from RC1.

## Not verified

- A full playthrough; real hardware; boss battles with the QOL addon.
- The floor-item name in a dungeon menu, which moved up one pixel with the dialogue text in RC3, has not been seen on screen.
- Shop, tailor / order panel, memory-stone save, link trade and printer screens. The tailor panel and the save screen have
  no scripted route; `check.py` guards their text statically.
- Quest routes through save and reload, the concert, and natural Scout Orb encounters.

## Tooling gap

`tools/research/modified_texts.py` does not know the writes of `costume_names.py` and `quiz_answers.py`, so it reports 737
unexplained bytes.
