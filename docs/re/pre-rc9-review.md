# Pre-RC9 coverage review

The initial audit used commit `ec76be2` (SHA-1 `8991e77ea0a9f81ea23c44760791194af72c578d`).
All 53 entries below are now translated. The existing list of 20 extraction banks contains all five
banks below. No additional bank of story dialogue was identified.

| Decimal bank | Entries fixed | ROM offsets | Evidence |
| --- | ---: | --- | --- |
| 29 | 18 | `077427`, `07765D–07786B` | Earth Cave entrance and 17 later messages including The Fool, doors, recipe and rabbit events |
| 40 | 29 | `0A3C2C–0A3FE0` | Devil's Tower entrance, rooms, save and escape prompts, trial, The Tower and rabbit events |
| 32 | 2 | `081F4D`, `083959` | Tortis greeting about Cless and a creature reaction |
| 26 | 2 | `069C5A`, `069F2C` | Chaos Cave “zero” and a spoken question |
| 33 | 2 | `085214`, `085D1F` | Two copies of a growl |

## Verification after translation

The normal `tools/check.py` run validates the 211 map records, the 53 pinned references in
`tests/map_messages.tsv`, extraction and translation membership, redirects, both split gift streams
and the full-ROM map audit without excluding addresses just because they appear in the script.
The approved map entries occupy 55 physical rows. The two gifts each span two rows and resolve
item A1 to Gold Button. There are no remaining candidates under this scan.

After building the main ROM and both addons, run the following with the project runtime and
`work/pylibs` on PYTHONPATH.

```text
python -X utf8 tools/research/map_message_qa.py vwf qol qol_plus
python -X utf8 tools/research/menu_upload_qa.py vwf qol qol_plus
python -X utf8 tools/research/issue2_qa.py
python -X utf8 tools/research/credit_sequences.py vwf qol qol_plus
```

The first test enters the live dispatcher before its redirect lookup, using the local checkpoint
`work/vwf/control_prefix_entry.state`. All 86 pages matched the expected 31 uploaded tiles per page,
including dynamic names and gifts. The screenshot sheets are in `work/qa/map_messages/<ROM stem>/`.
The menu test cold boots each ROM, calls the game's uploader on all 27 lists, and compares 965
fixed pictures with the font renderer before and after 255 calls to the game's text writer.
It uses bounded test fields across the ranges in `script/menu_labels.py`. These are synthetic writes.
This test cannot find a writer outside those ranges. The issue 2 route additionally stages actual
menu redraws, six names, two- and three-digit prices, and returning from Fire Mage preview.

## Alternate opening

The bonus-room conversation at `099179–0991D6` offers a version for children. Its event script
at `09EB87` references the offer and choice. The scene 7 opening routine at `032B53` selects a
script via `D241` and the table at `032C01`. The normal script at `032691` has 16 staff cards
in English. The original alternate script at `0328DA` showed the same staff with eight informal
Japanese job descriptions, Japanese names and different graphics, then an English NAMCO card.
The game renders this text independently of the map dialogue. Both sequences were run via the
scene dispatcher on all three builds. The bonus-room route itself was not played through.

`tools/opening_credits.py` now reuses the 16 English name pointers from the standard sequence
and puts eight English job descriptions in the former Japanese name pool. The build and
`tools/check.py` verify both selectors, every role and name, timing, character commands and
the NAMCO card. The emulator test reads each ROM directly, then compares the RGB pixels of
both sheets with the original standard opening and the reviewed English alternate preview.
See `work/qa/credits/<ROM stem>/standard.png` and `alternate.png`. When intentionally changing
the credits, inspect both sheets before updating the reference hashes in `credit_sequences.py`.

## Reproduce the initial scan

Run `python -X utf8 tools/research/audit_map_text.py` after building. The optional `--screens` flag needs
the project PyBoy runtime and local `work/vwf/control_prefix_entry.state`. The tab-separated inventory
is in `work/map_text_review.tsv`. Screenshots and the contact sheet are in `work/qa/map_text/`.
The previews inject each source pointer at bank 5 address `4086` before the translation lookup.
They verify rendering, not normal playthrough access. The prologue background and dynamic operands
such as character names and reward items come from the checkpoint. A preview may show part of a message.

The scan found 211 bank 7 records with 35 distinct event/text pointer pairs. For example, the record
at `01D369` points to Earth Cave text at `077427`. The associated script starts at `070001`.
The relative operand `36 02` at `070C03` adds `0236` to that text base, reaching `07765D`.
This explains why searching for absolute pointers alone misses the later dialogue.
The two untranslated entrance bases have seven and six map references respectively.
All 21 dungeon entrance captions with the Japanese entrance suffix were checked separately.

The audit looks for unchanged Japanese at map bases and possible relative offsets following 00/01,
with stream boundaries decoded by `dialogue_stream.tokens`. It does not decode all event opcodes.
Offset matches can be accidental. It can miss partially patched strings, non-map systems and strings
outside the scanned map format. A scan across all 128 original banks for prose, banners and repeated
Japanese word fragments also found alternate credits in bank 12 (a pointer at `0328E1` to `032989`),
debug-style choices in bank 42 and old name tables. Check the alternate opening separately.
Raw Japanese bytes in a relocated table do not establish that the game still displays it.

## Why the original checks passed

- 48 entries fell outside the extractor's permitted run starts. Earth Cave starts its zero-delimited
  run at `07740D`, 26 bytes before the caption. Tortis starts at `081F4A`, three bytes before the
  greeting. Bank 29's second interval stops at `0775A0` and bank 40 has no second interval.
  The code between the two text areas must stay excluded.
- Two bank 26 entries lack a required prose ending. Three reactions fail the Japanese density threshold
  because they contain many punctuation marks. Keep these filters for unknown binary data and admit
  independently verified starts separately.
- The two item gifts at `0777BB` and `0A3F2B` have an embedded zero in `05 C8 A1 00`.
  The existing split-item path handles both now.
- The previous checks validated only known rows and redirects. Detection remains separate from the
  translation writes so newly detected offsets can be reviewed.

## Menu recurrence

Issue 2 combined a missing string with two ways a fixed label can break. A later name upload can
replace its graphics, or a hardcoded separator loop can reuse one of its pictures. The label generator
checks its initial pictures. The issue 2 checks now also reserve the two pages' dynamic ranges and dots.
Rerunning `tools/research/issue2_qa.py` passed on VWF, QOL and QOL Plus, including returning from preview.

The same price-fill loop occurs in the shop at `022410` and `022559`, where tile `7A` is explicitly
blank. Monster data's last eight-cell item field at `0272D4` uses `69–70`, just below its labels at
`71`. The printer's dynamic field begins at `23`, just above its low fixed tiles `20–22`.
No additional collision was confirmed. All 27 pages have explicit reservations checked against the
ROM upload tables. Raw glyph-list scans cannot account for the bold picture uploads on their own.
