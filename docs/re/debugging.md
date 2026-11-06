# Debugging the GB core (what works, what does not)

The renderer work needs a debugger. PyBoy gives one PC sample per frame and no watchpoints, so this was the project's
wall for many rounds. mGBA 0.10 does have scripting, and two builds are now in the workspace
(`mGBA-0.10.5-win32/`, `mGBA-0.10.5-ubuntu64-oracular.tar.xz`). Both contain Lua 5.4.7 statically linked.

## The working bridge

`tools/hooks/vwfdbg.lua` + `tools/mgbadbg.py` + `tools/mgba_session.ps1`.

The Lua side is the TCP **client**: it connects out to a Python listener. This matters because mGBA's `socket:accept()`
blocks the emulator thread, which would stall the very stepping we want; connecting out keeps control frame-by-frame.

`mgba_session.ps1` starts mGBA with `-C mute=1 -C volume=0 -C showFps=0`, opens Tools > Scripting, executes
`dofile("<path>")` **in the Scripting prompt line** and then hides both windows. Two things learned the hard way:

- The Scripting window's `QPlainTextEdit` (the editor pane) is **read-only through UI Automation** and keyboard paste
  does not reach it. The `QLineEdit` above it is a **Lua REPL** - it executes whatever you put in it - and it *does*
  accept `ValuePattern.SetValue`. So load the script with `dofile("...")` typed into the prompt, not by pasting code.
- Hiding the window with `ShowWindow(SW_HIDE)` works and the emulator keeps running, which answers the "stop popping up
  in front of me" complaint without needing WSL.

Verified working commands: `ping`, `step N`, `frame N`, `read ADDR LEN`, `key NAME`, `shot PATH`.
`emu:step()` really is one instruction - this is the primitive the project did not have before.

## The blocker found immediately

`emu:readRegister()` is **not wired up for the GB core**. Asking for `pc`, `a`, `sp`, `bc` and the rest returns values
around 199,000,000 that differ per register - they are pointers to internal structs, not 8/16-bit values. Confirmed from
inside Lua:

```
local v=emu:readRegister("pc")  ->  TYPE=number VAL=199253944
regs: a=199260895 b=199260672 c=199260776 d=199260870 e=199260768 f=199260848
      h=199260927 l=199260843 sp=199278839 pc=199253944 bc=199229544
```

So Lua can step and read memory, but **cannot report the program counter** - which is exactly what is needed to name the
instruction that writes a tile.

## Also learned

- Lua has `io` and `os` available in this sandbox (unlike what the API docs suggest), so a script can write files
  directly instead of needing the socket for output.
- `emu.memory` domains are addressed by **domain offset, not bus address**: `readd vram 9800` returned all `FF` because
  VRAM's base is `$8000`, so the correct offset is `0x1800`. Use plain `read ADDR LEN` (bus space) for tile maps.
- mGBA's Tools menu also has **"Open debugger console…"** and **"Start GDB server…"**. The GDB stub did not open a port
  for a GB ROM. The debugger console uses a different register path than the scripting API and is the next thing to
  test: if `r` prints a sane 16-bit PC there, the plan is to narrow the moment with Lua (step + VRAM compare) and use
  the console to read PC at that point.

## Next steps, in order

1. Open the debugger console and check `r` / `s` give a real GB PC. If yes, the renderer hunt is unblocked.
2. If not, drive PC out of the ROM: patch a candidate call site to store its own address into WRAM, then use Lua
   (`loadFile` + `loadStateFile` + `frame N`) to search candidates automatically - a coverage search rather than a
   debugger.
3. If neither works, the practical fallback is a GB debugger with real watchpoints (BGB on Windows), which is not
   installed and would need to be fetched.
