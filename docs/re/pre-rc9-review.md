# Pre-RC9 coverage review

Reviewed the working VWF ROM at commit `ec76be2` (SHA-1 `8991e77ea0a9f81ea23c44760791194af72c578d`).
Hold the release until the following map text is handled. No new bank full of story dialogue was identified.
The existing list of 20 extraction banks contains all five banks below.

| Decimal bank | Untranslated entries | ROM offsets | Evidence |
| --- | ---: | --- | --- |
| 29 | 18 | `077427`, `07765D–07786B` | Earth Cave entrance and 17 later messages including The Fool, doors, recipe and rabbit events |
| 40 | 29 | `0A3C2C–0A3FE0` | Devil's Tower entrance, rooms, save and escape prompts, trial, The Tower and rabbit events |
| 32 | 2 | `081F4D`, `083959` | Tortis greeting about Cless and a creature reaction |
| 26 | 2 | `069C5A`, `069F2C` | Chaos Cave “zero” and a spoken question |
| 33 | 2 | `085214`, `085D1F` | Two copies of a growl |

## Reproduce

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

## Why the checks passed

- 48 entries fell outside the extractor's permitted run starts. Earth Cave starts its zero-delimited
  run at `07740D`, 26 bytes before the caption. Tortis starts at `081F4A`, three bytes before the
  greeting. Bank 29's second interval stops at `0775A0` and bank 40 has no second interval.
  The code between the two text areas must stay excluded.
- Two bank 26 entries lack a required prose ending. Three reactions fail the Japanese density threshold
  because they contain many punctuation marks. Keep these filters for unknown binary data and admit
  independently verified starts separately.
- Import the two item gifts at `0777BB` and `0A3F2B` as complete messages. The zero in
  `05 C8 A1 00` belongs to the control operand. Preserve the original selector and test with an item.
- The build checks validate known rows and redirects. Add independent map coverage checks for verified
  addresses and review any newly detected offsets. Keep detection separate from automatic writes.

## Menu recurrence

Issue 2 combined a missing string with two ways a fixed label can break. A later name upload can
replace its graphics, or a hardcoded separator loop can reuse one of its pictures. The label generator
checks its initial pictures. The issue 2 checks now also reserve the two pages' dynamic ranges and dots.
Rerunning `tools/research/issue2_qa.py` passed on VWF, QOL and QOL Plus, including returning from preview.

The same price-fill loop occurs in the shop at `022410` and `022559`, where tile `7A` is explicitly
blank. Monster data's last eight-cell item field at `0272D4` uses `69–70`, just below its labels at
`71`. The printer's dynamic field begins at `23`, just above its low fixed tiles `20–22`.
No additional collision was confirmed in those checks. Across all 27 label pages, model the maximum
tile range for each writer and hardcoded tile reader, then verify transitions with full lists, long names
and return paths. Raw glyph-list scans cannot account for the bold picture uploads on their own.
