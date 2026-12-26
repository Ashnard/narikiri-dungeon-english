# QOL addon

An optional patch applied on top of the finished English RC7 ROM. It changes no text and does not touch the save
format. Pick one of the two versions, not both.

| Version | What it does | Patch |
| --- | --- | --- |
| **QOL** | Text about twice as fast, battles about 1.8 times as fast (hold START for a slower battle), running by default (hold A to walk) | `dist/Narikiri Dungeon GBC English RC7 - QOL addon.bps` |
| **QOL Plus** | All of QOL, half as many random encounters, double EXP, CP and GALD from enemies | `dist/Narikiri Dungeon GBC English RC7 - QOL Plus addon.bps` |

QOL Plus changes the game's balance; QOL does not change any numbers.

## How to apply

1. Apply `Narikiri Dungeon GBC English RC7.bps` to the clean Japanese dump.
2. Apply **one** addon patch to the ROM from step 1.
3. Cold boot. Battery saves carry over; emulator savestates made on another build should not be used.

| ROM | SHA-1 |
| --- | --- |
| RC7 (input of the addon) | `75cf839ed3c8ecd741ea0fcdbe1482ad74602fdb` |
| RC7 + QOL | `86d715b94063c297804dc794ff2a5feaff513980` |
| RC7 + QOL Plus | `af723762d83b8911f1f216c9996da88952ac5b67` |

Each addon patch fits only the release it is named after.

Build: `python -X utf8 tools/build_qol.py --source build/topnd_en_rc7.gbc --bps 7`. Without arguments it patches the
working build and writes only `build/topnd_en_qol.gbc` and `build/topnd_en_qol_plus.gbc`. Every write checks the bytes
it replaces, and every code cave must be empty.

## How each part works

- **Text** (`01:4CDB`, cave `01:7A28`): text state 7 printed one glyph per VBlank and then waited out the speed counter.
  The cave prints one per VBlank and rests on every fourth. (Up to RC5 it never rested. It also allowed three per VBlank, but
  the queue never held more than one.) The text-speed option therefore has no effect with the addon.
- **Running** (`06:60B7`): the test of the held A button is inverted.
- **Battle** (`46:45A6`, `46:45EC`, `46:4745`, caves `46:7B5A` and `46:7BA0`): a pass of the battle loop costs about 0.8
  frame, so skipping waits alone hardly helped. The loop now runs in the CPU's double-speed mode and does two passes
  on every second frame, so three in two frames (up to RC5: two on every frame). START restores one pass per frame, which is
  still a little quicker than the original because no frame is missed.
  The speed goes back to normal when the battle loop ends. On an original Game Boy, which has no double speed, the switch
  is skipped (since RC4; its `STOP` would freeze that console), so battles are only a little faster there.
- **Encounters** (`07:7DA9`, cave `07:7E0C`): the rolled number of steps is doubled, capped at 255.
- **Rewards** (`44:411E`, `44:4157`, `44:418E`, cave `44:7BA3`): the summed enemy EXP, CP and GALD are doubled, capped at
  65535. The fixed CP bonus the results screen adds per battle (`D8F9`) is not, so 9 CP (4 + 5) becomes 13 (8 + 5).

## Measured (emulator)

| | RC7 | QOL | QOL, START held | QOL up to RC5 |
| --- | --- | --- | --- | --- |
| Battle against Arche, frames per pass of the battle loop | 1.33 | 0.73 | 1.15 | 0.54 |
| The same as a speed | 1x | 1.8x | 1.2x | 2.5x |
| Opening text, letters per second | 24 | 53 | | 71 |
| Steps in 60 frames, plain / A held | 3 / 6 | 6 / 3 | | 6 / 3 |

Compare passes, not whole battles: random numbers follow the timing, so every battle plays out differently.
In an ordinary battle at RC2, QOL gave 38 EXP and 38 GALD, and QOL Plus 76 and 76.

Checked in PyBoy on RC6 (the addon code is unchanged in RC7), with both versions: the battle against Arche to its end, with the item menu opened on the way, the
opening (every page read the same as without the addon; QOL also in original Game Boy mode), and every pause menu page except
Suspend. The faster addon of RC2 was also checked in gbemu-cli.

## Not verified

- **Real hardware or a flash cart.** Switching CPU speed with the screen on is allowed, but may flicker for a moment.
- Music tempo in battle was judged from the code (it is driven by VBlank), not by listening.
- Other boss battles, link features, and a full playthrough.
- An early version of the battle patch froze in PyBoy when a battle ended; the released version uses its own speed
  switch, which does not poll the flag that caused it.
