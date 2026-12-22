# Release candidate 2 (RC2) - Narikiri Dungeon GBC English

Built on December 21, 2026 from a full review of the RC1 translation. An optional QOL addon goes on top of it:
[`qol-addon.md`](qol-addon.md).

| | |
| --- | --- |
| ROM | `build/topnd_en_rc2.gbc` - 4,194,304 bytes, SHA-1 `ee912a3bb7e315d549818a24cfd2686afd9afa11` |
| Patch | `dist/Narikiri Dungeon GBC English RC2.bps` - 197,124 bytes |
| Applies to | 2 MiB Japanese dump, SHA-1 `ef322f4160ceebd8da67758ebd73225190af6d23` |

## The RC1 patch file does not work in normal patchers

`tools/make_bps.py` wrote a private variant of BPS that only its own decoder could read. Its "round trip" check used that
same decoder, so it always passed. Every `.bps` file made before RC2 (Beta1-Beta42 and RC1) is affected; the Beta `.ips`
files are not made by this tool. RC2 and the addon use the published format and were also checked with a second decoder
written from the specification. They have not been run through Flips or another patching program yet.

## Changes since RC1

- **Leftover Japanese:** the `゛` and `゜` keys are gone from the name-entry keyboard. The remaining Japanese graphics runs
  in the ROM are no longer referenced by any screen.
- **Typed answers:** the quiz passwords the player types are now English words that match the dialogue that teaches them
  (`NO IDEA`, `I SEE`, `JUGGLER`...), with prompts and field lengths to match.
- **Costume names:** one name of at most 8 letters per costume in every list, instead of clipped forms.
- **Recipes:** costume recipe scrolls corrected, including three that named the wrong ingredients (MORRISON, SMITH,
  ASSASSIN).
- **Dialogue:** 256 reviewed lines: garbled or misleading wording, place names, spell names, personality traits that now
  match the on-screen labels, a merchant called SHE who is a man, and room banners kept to one page.
- **Status page:** the experience label is `EXP` (was `TRN`).

## Verification

- `tools/check.py`: 49 of 49 guards, including cold boot of both builds.
- VWF audit: 0 fallback pages, 0 row overflows.
- In the emulator: the quiz screen accepts `NO IDEA` and rejects `NO IDEB`; keyboard, costume list, costume page, room
  banner, prologue and battles looked right.

## Not verified

- No full playthrough. The reviewed lines were checked by the tools, not all seen in play.
- Shop, tailor, memory-stone save and link screens were not revisited for RC2.
- Real hardware.
