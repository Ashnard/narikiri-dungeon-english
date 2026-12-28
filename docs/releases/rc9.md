# Tales of Phantasia: Narikiri Dungeon — English RC9

RC9 fixes all four reports in [issue #2](https://github.com/Ashnard/narikiri-dungeon-english/issues/2)
and translates additional text found while investigating the Water Cave entrance.

## What changed since RC8

- **Water Cave** now shows its entrance sign in English.
- **Cloth Change** displays Scholar correctly and keeps the header intact when the list fills up.
- **Cloth Making** shows dotted prices instead of repeated `Hd` characters. Returning from a costume
  preview also clears the stray letter beside Back.
- **53 more messages** are in English, including Earth Cave and Devil's Tower entrances, room
  descriptions, trial prompts, rewards and conversations. The review also found text in Chaos Cave
  and Tortis.
- **The alternate opening** offered in the bonus room now uses English staff names and eight
  kid-friendly job descriptions. It keeps the original character art and timing.

## Installing RC9

1. Back up your battery save. Start with your own clean 2 MiB Japanese Game Boy Color ROM, even
   if you already play an older English version.
2. Use a BPS patcher such as [Flips](https://github.com/Alcaro/Flips) to apply
   `Narikiri Dungeon GBC English RC9.bps`. Save the resulting 4 MiB English ROM as a new file.
3. For the original game speed and balance, stop here. Otherwise apply **one** RC9 addon to the
   English ROM from step 2. Each addon expects the same English input. Do not stack them.
4. Cold boot the game. To continue, use your battery save through the in-game load menu.
   Avoid savestates from earlier builds.

| Optional patch | Changes |
| --- | --- |
| `Narikiri Dungeon GBC English RC9 - QOL addon.bps` | Faster text and battles, running by default. Hold A to walk or START to slow battles. |
| `Narikiri Dungeon GBC English RC9 - QOL Plus addon.bps` | Includes QOL, halves random encounters and doubles enemy EXP, CP and GALD. |

## Check your ROM

| ROM | SHA-1 |
| --- | --- |
| Japanese input | `ef322f4160ceebd8da67758ebd73225190af6d23` |
| English RC9 | `3b3eb3da9cbcdec95aad5c66cc6eaeb15153a0ae` |
| English RC9 + QOL | `806d5c2deb825e0a9db09b53f3e9272cae1ef671` |
| English RC9 + QOL Plus | `aa620b456c20e583d0e4fbc3c11d971e869e1918` |

## Testing and feedback

All three patches reproduced the tested ROMs byte for byte. Each build cold booted in PyBoy,
completed the battle against Arche and passed checks for the four reported bugs, 86 dialogue
pages, 27 menu pages and both opening sequences. Some checks start directly at the affected scene.
RC9 has yet to receive a full playthrough or testing on physical hardware.

If you [report a problem](https://github.com/Ashnard/narikiri-dungeon-english/issues/new/choose),
please include your addon choice, emulator or hardware, steps to reproduce and a screenshot or save
if possible. Please leave ROMs out of reports.
