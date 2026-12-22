# Headless emulation harness

Every claim about menus, text and fonts in this project is produced by running the dump and reading pixels and RAM,
never by eyeballing the ROM. This file records which emulator and driver work, and how.

## What runs

| Tool | Verdict |
|---|---|
| `mGBA.exe` (Qt, `C:\Program Files\mGBA\mGBA.exe` 0.10.5) | Boots, but cannot render or script without a desktop session; Lua scripting (`-C script=...`) is not reachable from the CLI, `-g` speaks the ARM-only GDB stub. **not used** |
| `mgba-sdl.exe` | Boots headless with `SDL_VIDEODRIVER=dummy`; no screenshot/input channel from the CLI. **not used** |
| PyBoy 2.9.0 (`work/pylibs`, cp312 wheel) | **used**. Window `null`, `set_emulation_speed(0)` (~1500 fps), deterministic `tick`, button input, save/load state, screen image, tile map and (via `pb.memory`) RAM. |

PyBoy must run on a Python that has numpy (`$RUNTIME_PY` in these notes), with `PYTHONPATH=<repo>/work/pylibs`.

## PyBoy API notes (learned the hard way)

- `pb.memory[addr]` / `pb.memory[a:b]` works for the CPU address space (WRAM `0xC000..0xE000` included).
- **Banked** slicing (`pb.memory[bank, 0xA000:0xC000]`) is buggy in 2.9.0 and rejects WRAM/VBANK ranges. Read full
  banks through `pb.memory.__reduce__()[2][0].__reduce__()[2]` instead: index `10` is the LCD object, whose state tuple
  carries the palette and (not) VRAM; index `18` is the RAM object. The object layout is internal - re-verify after
  any PyBoy upgrade.
- `pb.get_tile(n).ndarray()` returns RGB 8x8 but the pipeline state at call time decides what is there; reading the
  frame (`pb.screen.ndarray`) and cutting 8x8 cells is the reliable route.
- `pb.button_press/release` + `tick` is the input path; `pb.tick(n, True)` with `PB.set_emulation_speed(0)`.

## Scripts

| Script | Purpose |
|---|---|
| `tools/research/boot_probe.py` | cold boot, frames at intervals |
| `tools/research/drive_probe.py` | presses START, captures the first menus |
| `tools/research/ramdump.py` | screen PNG + WRAM/VRAM/HRAM/OAM/registers for a given key sequence |
| `tools/research/screen_glyphs.py` | cuts glyphs out of a text row and prints them as ASCII art (the ground truth for the charmap) |
| `tools/research/vram_text.py`, `tools/research/vramtext2.py` | BG tile map dump for a scene |
| `tools/research/glyphs3.py` | renders a run of VRAM tiles as a PNG sheet |

Screenshots for documentation live in `work/` (gitignored); copy the ones worth keeping into `docs/screenshots/`.

## Battery saves, and the route to the boss battle

- PyBoy loads and writes **`<rom>.gbc.ram`**, not `.sav`. A save copied beside the ROM as `.sav` is silently ignored:
  the title menu then offers only `NEW GAME` and it looks as though the save is corrupt. Copy it to `<rom>.gbc.ram`
  instead - the layouts match byte for byte (the player's `KLUE` sits at file offset 16917 in both).
- `build/topnd_en_beta25.sav` is the player's save **taken right before the boss room** (party LV 8, GALD 876). With it
  in place as `<rom>.gbc.ram`, the route to the Sylph battle is:
  1. START, then A twice (CONTINUE, then `LOAD DATA?` = Y).
  2. Press A three times to clear the prep room's message - movement is ignored until it is gone.
  3. Move **3 tiles up**, then hold **right until the screen teleports** (three 18-frame holds from the spawn point).
  4. **Press A to clear the `FINAL FLOOR` room banner.** Until that banner is dismissed the d-pad does nothing at all -
     it reads exactly like a freeze. This is the trap that cost the most time on this route.
  5. Move up to the trigger tile, then press A through three cutscene pages (`YOU FACE TRIALS?` /
     `I AM SYLPH, THE WIND SPIRIT.` / `SHOW ME YOUR COURAGE.`) and the battle starts.
- `tools/research/font_bank_test.py` drives exactly this route as its second scenario, so it doubles as a regression
  check that the save still reaches the battle.
- A stale `build/topnd_en_vwf.gbc.ram` (or `build/topnd_en.gbc.ram` for the classic base) beside the ROM is why a plain
  run boots into the file menu instead of a new game; delete it for a cold start.
