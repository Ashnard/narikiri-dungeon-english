# Research probes

Throwaway-quality but repeatable scripts used to reverse-engineer the game. They are evidence collectors, not part
of the build: `tools/build.py` (phase 3) will not import anything here. Every finding they produced is written up in
`docs/re/`, with the script that proves it named.

## Running them

They need PyBoy (headless) and an interpreter with numpy. The one that works on this machine is described in
`AGENTS.md`; install with `python -X utf8 tools/setup_emu.py`, which puts PyBoy in `work/pylibs`.

```sh
export PYTHONPATH="$(pwd)/work/pylibs"
cd tools/research                      # nd.py is imported from here
$RUNTIME_PY -X utf8 page_probe.py 4    # prologue pages 1-4 + tile runs -> work/pages/
$RUNTIME_PY -X utf8 boot_probe.py      # cold boot, frames at intervals -> work/boot/
$RUNTIME_PY -X utf8 drive_probe.py     # title -> start menu -> prologue -> work/drive/
$RUNTIME_PY -X utf8 screen_glyphs.py <rom> <name> --page N 14 2 14   # glyph art of one line
```

## What each one is for

| Script | Produces | Used by |
|---|---|---|
| `nd.py` | shared driving helpers (`open_prologue`, `prologue_page`, `settle`, `press`, `text_tiles`) | every script below |
| `page_probe.py` | prologue page walk + per-page tile run (regression check for swallowed presses) | `docs/re/font.md` |
| `boot_probe.py` | screen every N frames from a cold boot | `docs/re/rom.md`, `docs/screenshots/` |
| `drive_probe.py` | the first three screens after START | `docs/re/font.md` |
| `vram_text.py`, `vramtext2.py` | BG tile map rows for a scene | `docs/re/font.md` (box geometry) |
| `screen_glyphs.py` | glyphs of one screen row as ASCII art, page-aware | **`docs/re/text.md` - the charmap ground truth** |
| `glyphs3.py` | a run of glyph tiles rendered as one sheet | font inventory (`docs/re/font.md`) |
| `ramdump.py` | screen + WRAM/VRAM/HRAM/OAM/registers for a key sequence | `docs/re/emulation.md` (PyBoy API notes) |
| `find_pattern.py` | searches ROM text for a byte pattern under a candidate map | `docs/re/text.md` (shows a map is wrong) |
| `kana_rows.py` | dumps the kana rows / ROM region as raw bytes | `docs/re/text.md` |
| `charmap_sim_table.py` | DISPROVEN map hypothesis; writes to `work/`, never `tbl/` | `docs/re/text.md` |

## Rules for adding a probe

- Print evidence, never silently "fix" a ROM or a table. Anything that writes under `tbl/`, `script/` or `build/`
  belongs in `tools/`, not here.
- Drive input through `nd.py`, never with fixed frame waits: a swallowed press silently reads the wrong page.
- When a finding it produced is promoted into `docs/re/`, name the probe in that note.
