# Headless emulation harness

Every claim about menus, text and fonts in this project is produced by running the dump and reading pixels and RAM,
never by eyeballing the ROM. This file records which emulator and driver work, and how.

## What runs

| Tool | Verdict |
|---|---|
| `mGBA.exe` (Qt, `C:\Program Files\mGBA\mGBA.exe` 0.10.5) | Boots, but cannot render or script without a desktop session; Lua scripting (`-C script=...`) is not reachable from the CLI, `-g` speaks the ARM-only GDB stub. **not used** |
| `mgba-sdl.exe` | Boots headless with `SDL_VIDEODRIVER=dummy`; no screenshot/input channel from the CLI. **not used** |
| PyBoy 2.9.0 (`work/pylibs`, cp312 wheel) | **used**. Window `null`, `set_emulation_speed(0)` (~1500 fps), deterministic `tick`, button input, save/load state, screen image, tile map and (via `pb.memory`) RAM. |

PyBoy must run on the runtime interpreter that has numpy:
`python`, with
`PYTHONPATH=<repo>\work\pylibs`.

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
| `tools/boot_probe.py` | cold boot, frames at intervals |
| `tools/drive_probe.py` | presses START, captures the first menus |
| `tools/ramdump.py` | screen PNG + WRAM/VRAM/HRAM/OAM/registers for a given key sequence |
| `tools/screen_glyphs.py` | cuts glyphs out of a text row and prints them as ASCII art (the ground truth for the charmap) |
| `tools/vram_text.py`, `tools/vramtext2.py` | BG tile map dump for a scene |
| `tools/glyphs3.py` | renders a run of VRAM tiles as a PNG sheet |

Screenshots for documentation live in `work/` (gitignored); copy the ones worth keeping into `docs/screenshots/`.
