# QOL addon

An optional patch applied on top of the finished English RC9 ROM. It changes no text and does not touch the save
format. Pick one of the two versions, not both.

| Version | What it does | Patch |
| --- | --- | --- |
| **QOL** | Text about twice as fast, battles about 1.8 times as fast (hold START for a slower battle), running by default (hold A to walk) | `dist/Narikiri Dungeon GBC English RC9 - QOL addon.bps` |
| **QOL Plus** | All of QOL, half as many random encounters, double EXP, CP and GALD from enemies | `dist/Narikiri Dungeon GBC English RC9 - QOL Plus addon.bps` |

QOL Plus changes the game's balance; QOL does not change any numbers.

## How to apply

1. Apply `Narikiri Dungeon GBC English RC9.bps` to the clean Japanese dump.
2. Apply **one** addon patch to the ROM from step 1.
3. Cold boot. Battery saves carry over; emulator savestates made on another build should not be used.

| ROM | SHA-1 |
| --- | --- |
| RC9 (input of the addon) | `3b3eb3da9cbcdec95aad5c66cc6eaeb15153a0ae` |
| RC9 + QOL | `806d5c2deb825e0a9db09b53f3e9272cae1ef671` |
| RC9 + QOL Plus | `aa620b456c20e583d0e4fbc3c11d971e869e1918` |

Each addon patch fits only the release it is named after. The QOL patch is 165 bytes and the QOL Plus patch 227 bytes.

Build: `python -X utf8 tools/build_qol.py --source build/topnd_en_rc9.gbc --bps 9`. Without arguments it patches the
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

## RC9 verification in PyBoy

The three RC9 snapshots matched at 18 non-battle checkpoints. The 22 opening pages matched across
all three builds in Game Boy Color mode and again in original Game Boy mode. For the latter, wait
90 frames after each title input. The automatic screen-stability probe missed the opening on QOL.

With the same A-button schedule, the Arche battle took 6,120 frames on RC9, 3,276 on QOL,
3,456 on QOL Plus and 5,040 on QOL with START held. CPU speed returned to normal in each run.
The battle menu needs inputs timed to battle entry because the addons reach it earlier.
All three opened the item list and completed the fight, earning 76, 76 and 152 GALD respectively.
Both addons also finished the fight in original Game Boy mode with CPU speed switching disabled.

## Earlier emulator measurements

| | RC8 | QOL | QOL, START held | QOL up to RC5 |
| --- | --- | --- | --- | --- |
| Battle against Arche, frames per pass of the battle loop | 1.35 | 0.75 | 1.18 | 0.54 |
| The same as a speed | 1x | 1.8x | 1.1x | 2.5x |
| Opening text, letters per second | 24 | 53 | | 71 |
| Steps in 60 frames, plain / A held | 3 / 6 | 6 / 3 | | 6 / 3 |

QOL Plus measures the same as QOL in battle (0.76 frames per pass). The battle rows count calls of the battle loop's
VBlank wait (`46:4745`) from battle entry until the battle function returns, tapping A every 36 frames: 6,120 frames on
RC8, 3,276 on QOL and 5,040 on QOL with START held. The opening row is the 22 printed pages before the naming screen:
2,005 frames on RC8 and 898 on QOL (about 2.2 times as fast, same text on both and on QOL Plus).

Compare passes, not whole battles: random numbers follow the timing, so every battle plays out differently.
In an ordinary battle at RC2, QOL gave 38 EXP and 38 GALD, and QOL Plus 76 and 76. On RC8 the Arche battle gave
100 EXP, 18 CP and 76 GALD on QOL, and 200 EXP, 28 CP and 152 GALD on QOL Plus: the enemy totals are doubled and the
fixed 8 CP bonus is not (10 + 8 becomes 20 + 8). The encounter roll stored 36 steps on RC8 and QOL, and 72 on QOL Plus.

Checked in PyBoy on RC8, with both versions: cold boot (identical title screen), the battle against Arche to its end
with the item menu opened and an item used on the way, the opening (all 22 pages the same tile for tile as without the
addon; also on an original Game Boy), all eight QA routes (their 18 non-battle checkpoints are pixel-identical to
RC8), and a whole battle on an original Game Boy, where the speed switch is skipped and both versions finish. The CPU
speed returns to normal after the battle (the emulator's KEY1 readback keeps bit 7 set, so read PyBoy's `double_speed`
flag, not `FF4D`). The faster addon of RC2 was also checked in gbemu-cli.

## Not verified

- **Real hardware or a flash cart.** Switching CPU speed with the screen on is allowed, but may flicker for a moment.
- Music tempo in battle was judged from the code (it is driven by VBlank), not by listening.
- Other boss battles, link features, and a full playthrough.
- An early version of the battle patch froze in PyBoy when a battle ended; the released version uses its own speed
  switch, which does not poll the flag that caused it.
