# QOL addon

An optional patch applied on top of the finished English RC6 ROM. It changes no text and does not touch the save
format. Pick one of the two versions, not both.

| Version | What it does | Patch |
| --- | --- | --- |
| **QOL** | Fast text, fast battles (hold START for a slower battle), running by default (hold A to walk) | `dist/Narikiri Dungeon GBC English RC6 - QOL addon.bps` |
| **QOL Plus** | All of QOL, half as many random encounters, double EXP, CP and GALD from enemies | `dist/Narikiri Dungeon GBC English RC6 - QOL Plus addon.bps` |

QOL Plus changes the game's balance; QOL does not change any numbers.

## How to apply

1. Apply `Narikiri Dungeon GBC English RC6.bps` to the clean Japanese dump.
2. Apply **one** addon patch to the ROM from step 1.
3. Cold boot. Battery saves carry over; emulator savestates made on another build should not be used.

| ROM | SHA-1 |
| --- | --- |
| RC6 (input of the addon) | `fbf15fcc6b7f226081cdce5c8f5d6ba54dfa24a2` |
| RC6 + QOL | `b6e1ac62ce1a5d42b7f58a138c2c23b96ca2f005` |
| RC6 + QOL Plus | `71afd04db2832d78b53445dcb063877d5461fba2` |

Each addon patch fits only the release it is named after.

Build: `python -X utf8 tools/build_qol.py --source build/topnd_en_rc6.gbc --bps 6`. Without arguments it patches the
working build and writes only `build/topnd_en_qol.gbc` and `build/topnd_en_qol_plus.gbc`. Every write checks the bytes
it replaces, and every code cave must be empty.

## How each part works

- **Text** (`01:4CDB`, cave `01:7A28`): text state 7 printed one glyph per VBlank and then waited out the speed counter.
  The cave prints up to three per VBlank and only starts another one on lines 144-148, so none is lost to the LCD.
  The text-speed option therefore has no effect with the addon.
- **Running** (`06:60B7`): the test of the held A button is inverted.
- **Battle** (`46:45A6`, `46:45EC`, `46:4745`, caves `46:7B5A` and `46:7BA0`): a pass of the battle loop costs about 0.8
  frame, so skipping waits alone hardly helped. The loop now runs in the CPU's double-speed mode and does two passes
  per frame. START restores one pass per frame, which is still quicker than the original because no frame is missed.
  The speed goes back to normal when the battle loop ends. On an original Game Boy, which has no double speed, the switch
  is skipped (since RC4; its `STOP` would freeze that console), so battles are only a little faster there.
- **Encounters** (`07:7DA9`, cave `07:7E0C`): the rolled number of steps is doubled, capped at 255.
- **Rewards** (`44:411E`, `44:4157`, `44:418E`, cave `44:7BA3`): the summed enemy EXP, CP and GALD are doubled, capped at
  65535. The fixed CP bonus the results screen adds per battle (`D8F9`) is not, so 9 CP (4 + 5) becomes 13 (8 + 5).

## Measured (emulator)

| | RC2 | QOL | QOL, START held | QOL Plus |
| --- | --- | --- | --- | --- |
| Same battle, frames to the reward | 3170 | 920 | 1640 | 920 |
| Prologue, frames spent printing text | 2216 | 760 | | |
| Steps in 60 frames, plain / A held | 3 / 6 | 6 / 3 | | |
| EXP / GALD of that battle | 28 GALD | 38 / 38 | | 76 / 76 |

The RC2 battle played out differently (random numbers follow the timing), so its reward is not comparable; compare QOL
with QOL Plus.

Checked in two emulators (gbemu-cli and PyBoy): full battles to the return to the field, and the prologue. In PyBoy,
also the battle item menu opened and closed mid-battle. All 24 prologue pages read the same as in RC2.

## Not verified

- **Real hardware or a flash cart.** Switching CPU speed with the screen on is allowed, but may flicker for a moment.
- Music tempo in battle was judged from the code (it is driven by VBlank), not by listening.
- Boss battles, link features, and a full playthrough.
- An early version of the battle patch froze in PyBoy when a battle ended; the released version uses its own speed
  switch, which does not poll the flag that caused it.
