/*
 * gbdbg.c: a headless Game Boy debugger built on binjgb's core.
 *
 * Why this exists: the renderer work needs to know WHICH INSTRUCTION writes a given VRAM address. PyBoy gives one PC
 * sample per frame with no watchpoints; mGBA's scripting API cannot read GB registers, and its debugger console is a
 * GUI window - which kept appearing on top of the user's desktop. binjgb's core is a plain C library whose debug build
 * exposes `emulator_get_registers()` (with PC), raw memory reads/writes, disassembly and a framebuffer, so it can be
 * driven entirely from a terminal in WSL: no window, no sound.
 *
 * The key command is `watch`, which steps ONE INSTRUCTION at a time and reports the program counter of the instruction
 * that changed a given address. That is a watchpoint implemented in software, and it is the capability the rest of the
 * project lacked.
 *
 * Build (needs a binjgb checkout; the clone is deliberately outside the repo):
 *   git clone --depth 1 https://github.com/binji/binjgb /tmp/binjgb
 *   gcc -O2 -I /tmp/binjgb/src -o gbdbg gbdbg.c \
 *       /tmp/binjgb/src/emulator-debug.c /tmp/binjgb/src/memory.c \
 *       /tmp/binjgb/src/common.c /tmp/binjgb/src/joypad.c -lm
 *
 * Protocol: one command per line on stdin, one or more reply lines on stdout, then a line "."
 *   frames N              advance N frames
 *   step N                execute N instructions
 *   regs                  A F B C D E H L SP PC
 *   read ADDR LEN         hex bytes from the bus (raw)
 *   write ADDR VAL        poke a byte
 *   dis ADDR              disassemble the instruction at ADDR
 *   watch ADDR MAXSTEPS   step until the byte at ADDR changes; report the PC that changed it
 *   press NAME            hold a button for one frame (a, b, start, select, up, down, left, right)
 *   shot PATH             write the current frame as a binary PPM
 *   save PATH / load PATH emulator state
 *   ticks                 current tick count
 *   quit
 */
#include <ctype.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>

#include "emulator-debug.h"
#include "joypad.h"

static Emulator* g_e;
static JoypadButtons g_joypad;

static void step_instruction(void);   /* defined below; watch_byte needs it first */
static void backtrace(void);          /* ditto for watch_map */
static void run_frames(unsigned n);   /* ditto for watch_vram */

static void reply(const char* fmt, ...) {
  va_list args;
  va_start(args, fmt);
  vprintf(fmt, args);
  va_end(args);
  printf("\n");
}

static void dump_regs(void) {
  Registers r = emulator_get_registers(g_e);
  reply("PC=%04X SP=%04X AF=%02X%02X BC=%02X%02X DE=%02X%02X HL=%02X%02X", r.PC,
        r.SP, r.A, (u8)(r.F.Z | (r.F.N << 1) | (r.F.H << 2) | (r.F.C << 3)), r.B,
        r.C, r.D, r.E, r.H, r.L);
}

/* Step one instruction at a time, watching one byte. Reports the PC of every instruction that changes it.
 * This is the whole point of the tool: it names the writer. */
static void watch_byte(unsigned addr, unsigned max_steps) {
  u8 before = emulator_read_u8_raw(g_e, (Address)addr);
  reply("WATCH start addr=%04X value=%02X", addr, before);
  for (unsigned i = 0; i < max_steps; i++) {
    Registers r = emulator_get_registers(g_e);
    u16 pc = r.PC;
    u8 bank = (u8)emulator_get_rom_bank(g_e, (Address)pc);
    step_instruction();
    u8 now = emulator_read_u8_raw(g_e, (Address)addr);
    if (now != before) {
      char text[64];
      emulator_disassemble(g_e, (Address)pc, text, sizeof(text));
      reply("HIT pc=%04X bank=%02X %02X>%02X  %s  (after %u steps)", pc, bank,
            before, now, text, i + 1);
      before = now;
    }
  }
  reply("WATCH end addr=%04X value=%02X pc=%04X", addr,
        emulator_read_u8_raw(g_e, (Address)addr), emulator_get_registers(g_e).PC);
}

static int set_button(const char* name, Bool value) {
  if (!strcmp(name, "a")) g_joypad.A = value;
  else if (!strcmp(name, "b")) g_joypad.B = value;
  else if (!strcmp(name, "start")) g_joypad.start = value;
  else if (!strcmp(name, "select")) g_joypad.select = value;
  else if (!strcmp(name, "up")) g_joypad.up = value;
  else if (!strcmp(name, "down")) g_joypad.down = value;
  else if (!strcmp(name, "left")) g_joypad.left = value;
  else if (!strcmp(name, "right")) g_joypad.right = value;
  else return -1;
  return 0;
}

/* VRAM reads are poisoned while the PPU owns it: read_u8_raw returns INVALID_READ_BYTE (0xFF) during modes 2/3, which
 * made an earlier watch report a phantom E0<->FF oscillation and point at a `nop`. Sample VRAM only when the LCD is off
 * or the PPU is in VBlank, and treat any other moment as "unknown" rather than a value. */
static int peek_vram(unsigned addr) {
  u8 lcdc = emulator_read_u8_raw(g_e, 0xFF40);
  u8 ly = emulator_read_u8_raw(g_e, 0xFF44);
  if ((lcdc & 0x80) && ly < 144) return -1;
  return emulator_read_u8_raw(g_e, (Address)addr);
}

/* Watch a VRAM byte, sampling only when it is readable. Presses KEY first if given, because the game only types text in
 * response to input and a watch cannot inject keys once it is stepping. */
static void watch_vram(unsigned addr, unsigned max_steps, const char* key) {
  if (key && *key) {
    if (set_button(key, TRUE) == 0) {
      emulator_set_joypad_buttons(g_e, &g_joypad);
      run_frames(1);
      set_button(key, FALSE);
      emulator_set_joypad_buttons(g_e, &g_joypad);
    }
  }
  int before = peek_vram(addr);
  reply("WATCHV start addr=%04X value=%s", addr,
        before < 0 ? "unreadable" : "ok");
  int printed = 0;
  for (unsigned i = 0; i < max_steps && printed < 12; i++) {
    u16 pc = emulator_get_registers(g_e).PC;
    u8 bank = (u8)emulator_get_rom_bank(g_e, (Address)pc);
    step_instruction();
    int now = peek_vram(addr);
    if (now < 0) continue;
    if (before >= 0 && now != before) {
      char text[64];
      emulator_disassemble(g_e, (Address)pc, text, sizeof(text));
      reply("HITV pc=%04X bank=%02X %02X>%02X  %s  (after %u steps)", pc, bank,
            before, now, text, i + 1);
      printed++;
    }
    before = now;
  }
  reply("WATCHV end value=%d", peek_vram(addr));
}

/* Step exactly one instruction.
 *
 * emulator_step() is emulator_run_until(ticks + 1), and that computes `check_ticks = MIN(until, max_audio_ticks)`. Once
 * the audio buffer is full max_audio_ticks sits in the past, check_ticks <= now, the loop body never runs and NO
 * instruction executes - it just returns AUDIO_BUFFER_FULL. A watch loop then spins millions of times without the
 * emulator moving, which is exactly what the first `watch` attempts did. Dropping the buffer position gives it budget
 * again; we never play audio, so discarding it is free. */
static void step_instruction(void) {
  AudioBuffer* ab = emulator_get_audio_buffer(g_e);
  if (ab) ab->position = ab->data;
  emulator_step(g_e);
}

/* Advance N whole frames.
 *
 * emulator_run_until is capped by max_audio_ticks, so once the audio buffer is full it returns after about 60 frames
 * regardless of the target and NO further frames execute. `settle` and the `frames` command called it directly, which made
 * every run past the first 60 frames a silent no-op - that is why earlier sessions measured this ROM as "does not boot
 * under binjgb": the PC never left the boot code because the emulator had stopped moving. Dropping the buffer position
 * gives it budget again, exactly as step_instruction does. */
static void run_frames(unsigned n) {
  for (unsigned i = 0; i < n; i++) {
    AudioBuffer* ab = emulator_get_audio_buffer(g_e);
    if (ab) ab->position = ab->data;
    emulator_run_until(g_e, emulator_get_ticks(g_e) + PPU_FRAME_TICKS);
  }
}

/* Reliable tile-map watchpoint.
 *
 * Raw VRAM reads are poisoned during modes 2/3 and sampling only in VBlank misses the write, so this does it in two
 * passes against a state snapshot:
 *   1. press KEY, then advance frame by frame until the map byte changes -> that identifies the frame;
 *   2. restore the snapshot, advance to one instruction before that frame, then step instructions one at a time,
 *      reading the map through emulator_get_tile_map() (which bypasses the PPU-blocked path) until it changes.
 * The PC reported is the instruction that performed the write.
 */
static u8 map_byte(TileMapSelect sel, unsigned addr) {
  TileMap map;
  emulator_get_tile_map(g_e, sel, map);
  unsigned base = (sel == TILE_MAP_9C00_9FFF) ? 0x9C00 : 0x9800;
  unsigned idx = addr - base;
  return (idx < TILE_MAP_SIZE) ? map[idx] : 0xFF;
}

/* Hold one button for one frame. The key "auto" alternates A and START, which is the only input sequence found so far
 * that walks this ROM to the prologue dialogue; a watch that cannot drive input can never observe text being drawn. */
static void press_frame(unsigned index, const char* key) {
  if (!key || !*key) return;
  const char* k = key;
  if (!strcmp(key, "auto")) k = (index & 1) ? "start" : "a";
  if (set_button(k, TRUE) == 0) {
    emulator_set_joypad_buttons(g_e, &g_joypad);
    run_frames(1);
    set_button(k, FALSE);
    emulator_set_joypad_buttons(g_e, &g_joypad);
  }
}

static void settle(unsigned frames) {
  run_frames(frames);
}

#define SETTLE_FRAMES 8

static void watch_map(unsigned addr, unsigned max_frames, const char* key, unsigned minval) {
  TileMapSelect sel = (addr >= 0x9C00) ? TILE_MAP_9C00_9FFF : TILE_MAP_9800_9BFF;
  FileData snapshot;
  /* Use the core's own initialiser: sizing the buffer by hand from s_emulator_state_size segfaulted, because
   * write_state then ran past the end of a buffer that was not the size it expected. */
  emulator_init_state_file_data(&snapshot);
  if (emulator_write_state(g_e, &snapshot) != OK) {
    reply("ERR cannot snapshot");
    file_data_delete(&snapshot);
    return;
  }

  u8 start = map_byte(sel, addr);
  reply("WATCHM start addr=%04X value=%02X", addr, start);
  unsigned frame = 0;
  /* Each iteration drives one button and settles, so the watch can walk the game to the dialogue itself. Filtering in
   * pass 1 matters: the box fill lands hundreds of frames before the glyph, and stepping instructions across that gap
   * costs orders of magnitude more than skipping frames. */
  for (; frame < max_frames; frame++) {
    press_frame(frame, key);
    settle(SETTLE_FRAMES);
    u8 now = map_byte(sel, addr);
    if (now != start && now >= minval) {
      reply("WATCHM change frame=%u %02X>%02X", frame, start, now);
      break;
    }
    start = now;
  }
  if (frame >= max_frames) {
    reply("WATCHM no change in %u frames", max_frames);
    file_data_delete(&snapshot);
    return;
  }

  /* pass 2: replay every iteration identically, then step through the settling frames of the one that mattered. The
   * presses have to be replayed too, or the second run follows a different timeline and the frame number is meaningless. */
  emulator_read_state(g_e, &snapshot);
  for (unsigned i = 0; i < frame; i++) {
    press_frame(i, key);
    settle(SETTLE_FRAMES);
  }
  press_frame(frame, key);
  u8 before = map_byte(sel, addr);
  int printed = 0;
  for (unsigned s = 0; s < SETTLE_FRAMES * 40000 && printed < 8; s++) {
    u16 pc = emulator_get_registers(g_e).PC;
    u8 bank = (u8)emulator_get_rom_bank(g_e, (Address)pc);
    step_instruction();
    u8 now = map_byte(sel, addr);
    if (now != before) {
      /* minval filters out box fill: the first writes are border/blank tiles, and the interesting write is the one that
       * puts a GLYPH tile (>= 0xE0) into the cell. */
      if (now >= minval) {
        char text[64];
        emulator_disassemble(g_e, (Address)pc, text, sizeof(text));
        reply("HITM pc=%04X bank=%02X %02X>%02X  %s  (step %u)", pc, bank, before,
              now, text, s + 1);
        printed++;
        backtrace();
      }
      before = now;
    }
  }
  reply("WATCHM end");
  file_data_delete(&snapshot);
}

/* Walk the stack looking for plausible return addresses and disassemble the CALL before each.
 * binjgb's own backtrace is GBA-only ("Stack tracing is not supported by this platform" in mGBA's console was the same
 * wall), but on GB the return addresses sit in plain sight on the stack, so scanning it is enough to find the callers
 * of the routine that writes a tile. */
static void backtrace(void) {
  u16 sp = emulator_get_registers(g_e).SP;
  reply("BT sp=%04X", sp);
  int shown = 0;
  for (int i = 0; i < 24 && shown < 8; i++) {
    u16 a = (u16)(sp + i * 2);
    u16 lo = emulator_read_u8_raw(g_e, (Address)a);
    u16 hi = emulator_read_u8_raw(g_e, (Address)(a + 1));
    u16 v = (u16)(lo | (hi << 8));
    if (v < 0x0100 || v > 0x7FFF) continue;
    char text[64];
    emulator_disassemble(g_e, (Address)(v >= 3 ? v - 3 : v), text, sizeof(text));
    reply("BT [%02d] stack=%04X -> %04X : %s", i, a, v, text);
    shown++;
  }
}

/* Same two-pass scheme as watch_map, but for a WRAM byte. WRAM has none of VRAM's accessibility problems, so a plain raw
 * read is reliable, and the watch can target the text engine's own state - in particular the column counter at 0xC705,
 * written once per placed character, which lands inside the routine that also computes the tile index. */
static void watch_wram(unsigned addr, unsigned max_frames, const char* key, unsigned minval) {
  FileData snapshot;
  emulator_init_state_file_data(&snapshot);
  if (emulator_write_state(g_e, &snapshot) != OK) {
    reply("ERR cannot snapshot");
    file_data_delete(&snapshot);
    return;
  }

  u8 start = emulator_read_u8_raw(g_e, (Address)addr);
  reply("WATCHW start addr=%04X value=%02X", addr, start);
  unsigned frame = 0;
  for (; frame < max_frames; frame++) {
    press_frame(frame, key);
    settle(SETTLE_FRAMES);
    u8 now = emulator_read_u8_raw(g_e, (Address)addr);
    if (now != start && now >= minval) {
      reply("WATCHW change frame=%u %02X>%02X", frame, start, now);
      break;
    }
    start = now;
  }
  if (frame >= max_frames) {
    reply("WATCHW no change in %u frames", max_frames);
    file_data_delete(&snapshot);
    return;
  }

  emulator_read_state(g_e, &snapshot);
  for (unsigned i = 0; i < frame; i++) {
    press_frame(i, key);
    settle(SETTLE_FRAMES);
  }
  press_frame(frame, key);
  u8 before = emulator_read_u8_raw(g_e, (Address)addr);
  int printed = 0;
  for (unsigned s = 0; s < SETTLE_FRAMES * 40000 && printed < 8; s++) {
    u16 pc = emulator_get_registers(g_e).PC;
    u8 bank = (u8)emulator_get_rom_bank(g_e, (Address)pc);
    step_instruction();
    u8 now = emulator_read_u8_raw(g_e, (Address)addr);
    if (now != before && now >= minval) {
      char text[64];
      emulator_disassemble(g_e, (Address)pc, text, sizeof(text));
      reply("HITW pc=%04X bank=%02X %02X>%02X  %s  (step %u)", pc, bank, before,
            now, text, s + 1);
      printed++;
      backtrace();
      before = now;
    }
  }
  reply("WATCHW end");
  file_data_delete(&snapshot);
}

/* Read one VRAM byte (0x8000..0x9FFF, VRAM bank 0) straight out of the emulator state.
 *
 * Raw bus reads of VRAM return INVALID_READ_BYTE (0xFF) while the PPU owns it, which is what made an earlier watch report a
 * phantom E0<->FF oscillation and point at a `nop`. emulator_get_tile_data() is a direct read of the state's VRAM, but it
 * rebuilds a 256x192 texture (49k pixels) per call, which is far too slow to run once per stepped instruction. The layout
 * it reads is replicated here instead: vram.data holds bank 0 at 0x0000 and bank 1 at 0x2000, so the CPU window offset is
 * the array offset for bank 0. Tile data is VRAM bank 0, and at the title's LCDC (0xEF, bit 4 set) tile n lives at
 * 0x8000 + n*16.
 *
 * This is what makes the title screen's baked art findable at all: the art is neither in the ROM verbatim nor under any
 * common storage transform, so the loader has to be caught in the act. */
static int td_byte(unsigned addr) {
  if (addr < 0x8000 || addr > 0x9FFF) return -1;
  return g_e->state.vram.data[addr - 0x8000];
}

/* Tile-data watchpoint: the same two-pass scheme as watch_map, for a byte in the tile-data region.
 *
 * Pass 1 steps whole frames until the byte changes, which is how the boot-time art load is located without knowing the
 * loader. Pass 2 restores the snapshot, re-runs to that frame, then steps ONE INSTRUCTION at a time and reports the PC,
 * the bank and the registers of the instruction that performed each write - for a copy loop that is the source pointer
 * (HL), the destination (DE) and the remaining count (BC), i.e. exactly the ROM address the redraw needs. */
static void watch_tile_data(unsigned addr, unsigned max_frames, int target) {
  FileData snapshot;
  emulator_init_state_file_data(&snapshot);
  if (emulator_write_state(g_e, &snapshot) != OK) {
    reply("ERR cannot snapshot");
    file_data_delete(&snapshot);
    return;
  }

  int start = td_byte(addr);
  reply("WATCHTD start addr=%04X value=%d target=%d", addr, start, target);
  unsigned frame = 0;
  for (; frame < max_frames; frame++) {
    settle(1);
    int now = td_byte(addr);
    int wanted = (target >= 0) ? (now == target) : (now != start);
    if (wanted) {
      reply("WATCHTD hit frame=%u %02X>%02X", frame, start, now);
      break;
    }
    start = now;
  }
  if (frame >= max_frames) {
    reply("WATCHTD no hit in %u frames", max_frames);
    file_data_delete(&snapshot);
    return;
  }

  emulator_read_state(g_e, &snapshot);
  settle(frame);
  int before = td_byte(addr);
  int printed = 0;
  for (unsigned s = 0; s < 5000000 && printed < 6; s++) {
    Registers r = emulator_get_registers(g_e);
    u16 pc = r.PC;
    u8 bank = (u8)emulator_get_rom_bank(g_e, (Address)pc);
    step_instruction();
    int now = td_byte(addr);
    if (now != before) {
      int wanted = (target >= 0) ? (now == target) : 1;
      if (wanted) {
        char text[64];
        emulator_disassemble(g_e, (Address)pc, text, sizeof(text));
        /* The source of a copy loop is whatever pointer the loop uses; report its bank and file offset too, because a
         * pointer in 0x4000..0x7FFF is only meaningful with the mapped bank. */
        u8 srcbank = (u8)emulator_get_rom_bank(g_e, (Address)r.HL);
        char src[40];
        if (r.HL < 0x4000) snprintf(src, sizeof(src), "file=%06X", r.HL);
        else if (r.HL < 0x8000) snprintf(src, sizeof(src), "file=%06X", srcbank * 0x4000 + (r.HL - 0x4000));
        else snprintf(src, sizeof(src), "not-rom");
        reply("HITTD pc=%04X bank=%02X %02X>%02X  %s  (step %u) HL=%04X DE=%04X BC=%04X A=%02X"
              "  [HL bank %02X %s]",
              pc, bank, before, now, text, s + 1, r.HL, r.DE, r.BC, r.A, srcbank, src);
        printed++;
        backtrace();
      }
      before = now;
    }
  }
  reply("WATCHTD end");
  file_data_delete(&snapshot);
}

/* Stop when execution reaches ADDR *with DE inside [LO,HI]* and dump the state there.
 *
 * The title art stager (bank 0:0x02B3) is one routine used for every graphics record, so stopping on its store alone lands
 * in whichever resource happens to be loading. Filtering on the destination picks out the record that writes the region of
 * interest - for the title's red box that is ext RAM 0xB560, i.e. `atde 02FC 2000000 1 B560 B5FF`. */
static void stop_at_de(unsigned target, unsigned max_steps, unsigned repeats,
                       unsigned lo, unsigned hi) {
  int shown = 0;
  for (unsigned s = 0; s < max_steps && shown < (int)repeats; s++) {
    Registers r = emulator_get_registers(g_e);
    if (r.PC == (u16)target && r.DE >= lo && r.DE <= hi) {
      char text[64];
      emulator_disassemble(g_e, (Address)r.PC, text, sizeof(text));
      reply("AT pc=%04X bank=%02X HL=%04X DE=%04X BC=%04X A=%02X  %s", r.PC,
            (u8)emulator_get_rom_bank(g_e, (Address)r.PC), r.HL, r.DE, r.BC, r.A, text);
      reply("AT source bytes at HL-1: %02X %02X %02X %02X %02X %02X %02X %02X",
            emulator_read_u8_raw(g_e, (Address)(r.HL - 1)),
            emulator_read_u8_raw(g_e, (Address)r.HL),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 1)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 2)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 3)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 4)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 5)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 6)));
      backtrace();
      shown++;
    }
    step_instruction();
  }
  reply("AT end hits=%d", shown);
}

/* Stop when execution reaches ADDR with HL inside [LO,HI] and dump the state there.
 *
 * Same idea as stop_at_de, but for the source pointer: every graphics record runs the same stager loop, so HL is what
 * distinguishes them - HL is the stream position, and at the loop head it equals record + 9, which no other record shares.
 * `athl 02E6 2000000 1 7965 7965` therefore stops exactly when the record that writes the title box starts streaming, with
 * its stream pointer still at the first byte. */
static void stop_at_hl(unsigned target, unsigned max_steps, unsigned repeats,
                       unsigned lo, unsigned hi) {
  int shown = 0;
  for (unsigned s = 0; s < max_steps && shown < (int)repeats; s++) {
    Registers r = emulator_get_registers(g_e);
    if (r.PC == (u16)target && r.HL >= lo && r.HL <= hi) {
      char text[64];
      emulator_disassemble(g_e, (Address)r.PC, text, sizeof(text));
      reply("AT pc=%04X bank=%02X HL=%04X DE=%04X BC=%04X A=%02X  %s", r.PC,
            (u8)emulator_get_rom_bank(g_e, (Address)r.PC), r.HL, r.DE, r.BC, r.A, text);
      backtrace();
      shown++;
    }
    step_instruction();
  }
  reply("AT end hits=%d", shown);
}

/* Stop when execution reaches ADDR and dump the state there: registers, the 3-byte record HL points at, and a backtrace.
 * This is how to see what feeds the map writer - the tile index in that record is the value a narrower advance has to
 * change, and dump_regs alone does not show the caller's arguments. */
static void stop_at(unsigned target, unsigned max_steps, unsigned repeats) {
  int shown = 0;
  for (unsigned s = 0; s < max_steps && shown < (int)repeats; s++) {
    if (emulator_get_registers(g_e).PC == (u16)target) {
      Registers r = emulator_get_registers(g_e);
      char text[64];
      emulator_disassemble(g_e, (Address)r.PC, text, sizeof(text));
      reply("AT pc=%04X bank=%02X HL=%04X DE=%04X A=%02X  %s", r.PC,
            (u8)emulator_get_rom_bank(g_e, (Address)r.PC), r.HL, r.DE, r.A, text);
      reply("AT record at HL: %02X %02X %02X %02X %02X %02X",
            emulator_read_u8_raw(g_e, (Address)r.HL),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 1)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 2)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 3)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 4)),
            emulator_read_u8_raw(g_e, (Address)(r.HL + 5)));
      backtrace();
      shown++;
    }
    step_instruction();
  }
  reply("AT end hits=%d", shown);
}

/* Execute N instructions, printing each one with the registers that matter for a copy loop. Used to read the glyph
 * routine directly instead of inferring its length, order and bank from a header dump. */
static void trace(unsigned count) {
  for (unsigned i = 0; i < count; i++) {
    Registers r = emulator_get_registers(g_e);
    char text[64];
    emulator_disassemble(g_e, (Address)r.PC, text, sizeof(text));
    reply("TR %02u %04X b%02X A=%02X BC=%04X DE=%04X HL=%04X %s", i, r.PC,
          (u8)emulator_get_rom_bank(g_e, (Address)r.PC), r.A, r.BC, r.DE, r.HL, text);
    step_instruction();
  }
}

/* Invoke a routine in isolation: set PC/A/B/SP, then step until RET.
 *
 * This is the unit test that has been missing all along - it lets a newly written routine be executed and its output
 * inspected without patching the game's own code paths, so a wrong routine cannot break rendering.
 * binjgb exposes no register setter, but gbdbg includes emulator.c, and REG is e->state.reg, so the fields are writable
 * here. */
static void invoke(unsigned addr, unsigned a, unsigned b, unsigned sp, unsigned maxsteps) {
  g_e->state.reg.PC = (u16)addr;
  g_e->state.reg.A = (u8)a;
  g_e->state.reg.B = (u8)b;
  g_e->state.reg.SP = (u16)sp;
  reply("CALL %04X A=%02X B=%02X SP=%04X", addr, a, b, sp);
  for (unsigned i = 0; i < maxsteps; i++) {
    u8 op = emulator_read_u8_raw(g_e, (Address)g_e->state.reg.PC);
    step_instruction();
    if (op == 0xC9) {  /* RET */
      reply("CALL returned after %u steps, PC=%04X", i + 1, g_e->state.reg.PC);
      return;
    }
  }
  reply("CALL hit the step limit (%u) without RET, PC=%04X", maxsteps,
        g_e->state.reg.PC);
}

int main(int argc, char** argv) {
  if (argc < 2) {
    fprintf(stderr, "usage: %s rom.gbc\n", argv[0]);
    return 1;
  }
  FileData rom;
  /* Result is {OK = 0, ERROR = 1}, so compare explicitly - `if (!file_read(...))` inverts the test and rejects a
   * perfectly good ROM. */
  if (file_read(argv[1], &rom) != OK) {
    fprintf(stderr, "cannot read %s\n", argv[1]);
    return 1;
  }
  EmulatorInit init;
  memset(&init, 0, sizeof(init));
  init.rom = rom;
  /* The core still allocates an audio buffer and divides by this rate, so 0 crashes with SIGFPE. Nothing ever opens an
   * audio device - only binjgb's SDL frontend does - so this stays silent. */
  init.audio_frequency = 44100;
  init.audio_frames = 1024;
  init.random_seed = 0;
  g_e = emulator_new(&init);
  if (!g_e) {
    fprintf(stderr, "emulator_new failed\n");
    return 1;
  }
  setvbuf(stdout, NULL, _IOLBF, 0);

  char line[512];
  while (fgets(line, sizeof(line), stdin)) {
    char cmd[64] = {0};
    unsigned a = 0, b = 0;
    char arg[256] = {0};
    if (sscanf(line, "%63s", cmd) != 1) continue;

    if (!strcmp(cmd, "quit")) break;
    else if (!strcmp(cmd, "watchm")) {
      unsigned waddr = 0, wframes = 0, wmin = 0;
      char wkey[32] = {0};
      sscanf(line, "%*s %x %u %31s %x", &waddr, &wframes, wkey, &wmin);
      watch_map(waddr, wframes, wkey, wmin);
    } else if (!strcmp(cmd, "watchw")) {
      unsigned waddr = 0, wframes = 0, wmin = 0;
      char wkey[32] = {0};
      sscanf(line, "%*s %x %u %31s %x", &waddr, &wframes, wkey, &wmin);
      watch_wram(waddr, wframes, wkey, wmin);
    } else if (!strcmp(cmd, "watchtd")) {
      unsigned waddr = 0, wframes = 0;
      int wtarget = -1;
      int n = sscanf(line, "%*s %x %u %x", &waddr, &wframes, (unsigned*)&wtarget);
      if (n < 3) wtarget = -1;
      watch_tile_data(waddr, wframes, wtarget);
    } else if (!strcmp(cmd, "td")) {
      unsigned a2 = 0;
      sscanf(line, "%*s %x", &a2);
      reply("TD %04X = %d", a2, td_byte(a2));
    } else if (!strcmp(cmd, "at")) {
      unsigned taddr = 0, tsteps = 0, trep = 1;
      sscanf(line, "%*s %x %u %u", &taddr, &tsteps, &trep);
      stop_at(taddr, tsteps, trep);
    } else if (!strcmp(cmd, "atde")) {
      unsigned taddr = 0, tsteps = 0, trep = 1, tlo = 0, thi = 0xFFFF;
      sscanf(line, "%*s %x %u %u %x %x", &taddr, &tsteps, &trep, &tlo, &thi);
      stop_at_de(taddr, tsteps, trep, tlo, thi);
    } else if (!strcmp(cmd, "athl")) {
      unsigned taddr = 0, tsteps = 0, trep = 1, tlo = 0, thi = 0xFFFF;
      sscanf(line, "%*s %x %u %u %x %x", &taddr, &tsteps, &trep, &tlo, &thi);
      stop_at_hl(taddr, tsteps, trep, tlo, thi);
    } else if (!strcmp(cmd, "trace")) {
      unsigned n = 48;
      sscanf(line, "%*s %u", &n);
      trace(n);
    } else if (!strcmp(cmd, "invoke")) {
      unsigned iaddr = 0, ia = 0, ib = 0, isp = 0xDFF0, imax = 4000;
      sscanf(line, "%*s %x %x %x %x %u", &iaddr, &ia, &ib, &isp, &imax);
      invoke(iaddr, ia, ib, isp, imax);
    } else if (!strcmp(cmd, "drive")) {
      unsigned n = 0;
      sscanf(line, "%*s %u", &n);
      for (unsigned i = 0; i < n; i++) {
        press_frame(i, "auto");
        settle(SETTLE_FRAMES);
      }
      reply("OK drive=%u pc=%04X", n, emulator_get_registers(g_e).PC);
    } else if (!strcmp(cmd, "bt")) {
      backtrace();
    } else if (!strcmp(cmd, "watchv")) {
      unsigned waddr = 0, wsteps = 0;
      char wkey[32] = {0};
      sscanf(line, "%*s %x %u %31s", &waddr, &wsteps, wkey);
      watch_vram(waddr, wsteps, wkey);
    } else if (!strcmp(cmd, "tiledata")) {
      /* Print tile bitmaps as ASCII art. Needed to tell a real font (glyph shapes, tile = code + 0x9F) from a scratch
       * area of sequentially numbered graphics, which look identical in the tile map alone.
       * TileData is a 256x192 byte-per-pixel texture of 32x24 tiles. */
      unsigned first = 0, count = 16;
      sscanf(line, "%*s %x %u", &first, &count);
      TileData data;
      emulator_get_tile_data(g_e, data);
      for (unsigned t = first; t < first + count; t++) {
        int x0 = (int)(t % 32) * 8;
        int y0 = (int)(t / 32) * 8;
        printf("TILE %02X\n", t);
        for (int y = 0; y < 8; y++) {
          printf("   ");
          for (int x = 0; x < 8; x++) {
            u8 px = data[(y0 + y) * TILE_DATA_TEXTURE_WIDTH + (x0 + x)];
            printf("%s", px ? "#" : ".");
          }
          printf("\n");
        }
      }
    } else if (!strcmp(cmd, "tilemap")) {
      /* Use binjgb's own tile-map accessor rather than raw bus reads: reading 0x9800 raw returned all 0xFF, which made
       * the map look empty and sent the first watchpoint to the wrong address. Both maps are printed because which one
       * the dialogue uses is exactly what we are trying to find out - 0x9800 came back all zeros. */
      char which[16] = {0};
      sscanf(line, "%*s %15s", which);
      TileMapSelect sel = (!strcmp(which, "9c00")) ? TILE_MAP_9C00_9FFF
                                                   : TILE_MAP_9800_9BFF;
      TileMap map;
      emulator_get_tile_map(g_e, sel, map);
      for (int row = 0; row < TILE_MAP_HEIGHT; row++) {
        printf("TM %s %02d ", which[0] ? which : "9800", row);
        for (int col = 0; col < TILE_MAP_WIDTH; col++)
          printf("%02X", map[row * TILE_MAP_WIDTH + col]);
        printf("\n");
      }
    } else if (!strcmp(cmd, "fbstat")) {
      FrameBuffer* fb = emulator_get_frame_buffer(g_e);
      int counts[4] = {0, 0, 0, 0};
      for (int i = 0; i < SCREEN_WIDTH * SCREEN_HEIGHT; i++) {
        RGBA c = (*fb)[i];
        if (c == RGBA_WHITE) counts[0]++;
        else if (c == RGBA_LIGHT_GRAY) counts[1]++;
        else if (c == RGBA_DARK_GRAY) counts[2]++;
        else counts[3]++;
      }
      reply("FB white=%d light=%d dark=%d other=%d", counts[0], counts[1],
            counts[2], counts[3]);
    } else if (!strcmp(cmd, "frames") && sscanf(line, "%*s %u", &a) == 1) {
      run_frames(a);
      reply("OK frames=%u pc=%04X ticks=%llu", a, emulator_get_registers(g_e).PC,
            (unsigned long long)emulator_get_ticks(g_e));
    } else if (!strcmp(cmd, "step") && sscanf(line, "%*s %u", &a) == 1) {
      for (unsigned i = 0; i < a; i++) step_instruction();
      reply("OK steps=%u pc=%04X", a, emulator_get_registers(g_e).PC);
    } else if (!strcmp(cmd, "regs")) {
      dump_regs();
    } else if (!strcmp(cmd, "read") && sscanf(line, "%*s %x %u", &a, &b) == 2) {
      printf("DATA ");
      for (unsigned i = 0; i < b; i++)
        printf("%02X", emulator_read_u8_raw(g_e, (Address)(a + i)));
      printf("\n");
    } else if (!strcmp(cmd, "write") && sscanf(line, "%*s %x %x", &a, &b) == 2) {
      emulator_write_u8_raw(g_e, (Address)a, (u8)b);
      reply("OK wrote %02X to %04X", b, a);
    } else if (!strcmp(cmd, "dis") && sscanf(line, "%*s %x", &a) == 1) {
      char text[64];
      emulator_disassemble(g_e, (Address)a, text, sizeof(text));
      reply("%04X: %s", a, text);
    } else if (!strcmp(cmd, "watch") &&
               sscanf(line, "%*s %x %u", &a, &b) == 2) {
      watch_byte(a, b);
    } else if (!strcmp(cmd, "press") && sscanf(line, "%*s %255s", arg) == 1) {
      if (set_button(arg, TRUE) < 0) {
        reply("ERR unknown button %s", arg);
      } else {
        emulator_set_joypad_buttons(g_e, &g_joypad);
        run_frames(1);
        set_button(arg, FALSE);
        emulator_set_joypad_buttons(g_e, &g_joypad);
        reply("OK pressed %s pc=%04X", arg, emulator_get_registers(g_e).PC);
      }
    } else if (!strcmp(cmd, "shot") && sscanf(line, "%*s %255s", arg) == 1) {
      FILE* f = fopen(arg, "wb");
      if (!f) {
        reply("ERR cannot write %s", arg);
      } else {
        FrameBuffer* fb = emulator_get_frame_buffer(g_e);
        fprintf(f, "P6\n%d %d\n255\n", SCREEN_WIDTH, SCREEN_HEIGHT);
        for (int i = 0; i < SCREEN_WIDTH * SCREEN_HEIGHT; i++) {
          RGBA c = (*fb)[i];
          fputc(c & 0xFF, f);
          fputc((c >> 8) & 0xFF, f);
          fputc((c >> 16) & 0xFF, f);
        }
        fclose(f);
        reply("OK shot %s", arg);
      }
    } else if (!strcmp(cmd, "save") && sscanf(line, "%*s %255s", arg) == 1) {
      reply(emulator_write_state_to_file(g_e, arg) == 0 ? "OK saved" : "ERR save");
    } else if (!strcmp(cmd, "load") && sscanf(line, "%*s %255s", arg) == 1) {
      reply(emulator_read_state_from_file(g_e, arg) == 0 ? "OK loaded" : "ERR load");
    } else if (!strcmp(cmd, "ticks")) {
      reply("TICKS=%llu", (unsigned long long)emulator_get_ticks(g_e));
    } else {
      reply("ERR unknown %s", cmd);
    }
  }
  emulator_delete(g_e);
  return 0;
}
