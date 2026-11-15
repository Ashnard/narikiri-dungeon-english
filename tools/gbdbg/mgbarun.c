/* mgbarun.c: headless libmgba runner for replaying a movie's savestate and inputs.
 *
 * mGBA's .mvl movies embed a raw 71680-byte GB savestate in their first zlib chunk, and libmgba's
 * core->loadState() takes exactly that blob. So the Qt frontend is not needed at all: load the ROM, load the
 * state, press keys, run frames, and dump the video buffer the core renders into.
 *
 * Usage:
 *   mgbarun ROM STATE FRAMES OUTPREFIX [STEPS]
 *     STATE      raw savestate from the movie
 *     STEPS      optional "first:last:key,..." schedule, e.g. "10:40:RIGHT,45:50:A"
 *   A PPM is written every 10 frames to OUTPREFIX_NNN.ppm.
 */
#include <mgba/core/core.h>
#include <mgba/core/interface.h>
#include <mgba/feature/video-logger.h>
#include <mgba/gb/core.h>
#include <mgba/internal/gb/input.h>
#include <mgba-util/vfs.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static struct mCore* core;
static color_t framebuf[256 * 256];

static void write_ppm(const char* path, int w, int h) {
  FILE* f = fopen(path, "wb");
  if (!f) return;
  fprintf(f, "P6\n%d %d\n255\n", w, h);
  for (int i = 0; i < w * h; i++) {
    color_t c = framebuf[i];
    unsigned char rgb[3] = {(c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF};
    fwrite(rgb, 1, 3, f);
  }
  fclose(f);
}

/* GB keys are bit INDICES (GB_KEY_A == 0), so the mask is 1 << index - using the enum value directly as a mask would
 * press nothing at all. */
static uint32_t key_bit(const char* name) {
  /* a literal mask, so individual bits can be probed without guessing the enum mapping */
  if (name[0] == '0' && (name[1] == 'x' || name[1] == 'X')) return (uint32_t) strtoul(name + 2, NULL, 16);
  if (!strcmp(name, "A")) return 1u << GB_KEY_A;
  if (!strcmp(name, "B")) return 1u << GB_KEY_B;
  if (!strcmp(name, "UP")) return 1u << GB_KEY_UP;
  if (!strcmp(name, "DOWN")) return 1u << GB_KEY_DOWN;
  if (!strcmp(name, "LEFT")) return 1u << GB_KEY_LEFT;
  if (!strcmp(name, "RIGHT")) return 1u << GB_KEY_RIGHT;
  if (!strcmp(name, "START")) return 1u << GB_KEY_START;
  if (!strcmp(name, "SELECT")) return 1u << GB_KEY_SELECT;
  return 0;
}

int main(int argc, char** argv) {
  if (argc < 5) {
    fprintf(stderr, "usage: %s ROM STATE FRAMES OUTPREFIX [first:last:KEY,...]\n", argv[0]);
    return 2;
  }
  const char* rom = argv[1];
  const char* statepath = argv[2];
  int frames = atoi(argv[3]);
  const char* prefix = argv[4];

  /* GBCoreCreate, not mCoreFind: mCoreFind picked the GBA core for this ROM (it reported 256x224 video) and then
   * segfaulted loading a 71680-byte GB savestate into it. */
  int isLog = strlen(rom) > 4 && !strcmp(rom + strlen(rom) - 4, ".mvl");
  if (isLog) {
    /* A .mvl is a video log: an initial savestate plus video dirty-writes, i.e. a recording of the SCREEN, not of input.
     * libmgba can play it back as if it were a core, which is the only way to actually watch the session. */
    struct VFile* vf = VFileOpen(rom, O_RDONLY);
    if (!vf) { fprintf(stderr, "cannot open log\n"); return 1; }
    core = mVideoLogCoreFind(vf);
    fprintf(stderr, "video-log core: %p\n", (void*) core); fflush(stderr);
    if (!core) { fprintf(stderr, "not a compatible video log\n"); return 1; }
    mCoreInitConfig(core, "headless");
    if (!core->init(core)) { fprintf(stderr, "init failed\n"); return 1; }
    if (!mCoreLoadFile(core, rom)) { fprintf(stderr, "cannot load log\n"); return 1; }
    fprintf(stderr, "log loaded\n"); fflush(stderr);
  } else {
  core = GBCoreCreate();
  fprintf(stderr, "core: %p\n", (void*) core); fflush(stderr);
  if (!core) { fprintf(stderr, "no core for %s\n", rom); return 1; }
  /* "sdl", not an invented port name: the input map defaults (keyA -> GB_KEY_A etc.) are registered per port, and with an
   * unknown port the map is empty, so setKeys silently did nothing - the CPU ran (DIV advanced) but the player never
   * moved and A never opened a box. */
  mCoreInitConfig(core, "sdl");
  if (!core->init(core)) { fprintf(stderr, "init failed\n"); return 1; }
  fprintf(stderr, "init ok\n"); fflush(stderr);
  unsigned vw = 0, vh = 0;
  core->desiredVideoDimensions(core, &vw, &vh);
  fprintf(stderr, "video %ux%u\n", vw, vh); fflush(stderr);
  core->setVideoBuffer(core, framebuf, 256);
  fprintf(stderr, "video buffer set\n"); fflush(stderr);
  if (!mCoreLoadFile(core, rom)) { fprintf(stderr, "cannot load rom\n"); return 1; }
  /* The GB model (DMG vs CGB) is settled by reset, and GBMemoryDeserialize copies VRAM/WRAM according to it. Without
   * this the deserialize memcpy ran with the wrong buffer sizes and segfaulted. */
  core->reset(core);
  const char* save = getenv("SAVE");
  if (save && *save) {
    struct VFile* sv = VFileOpen(save, O_RDONLY);
    if (sv) {
      if (!core->loadSave(core, sv)) fprintf(stderr, "save load failed: %s\n", save);
      sv->close(sv);
    } else {
      fprintf(stderr, "cannot open save: %s\n", save);
    }
  }
  /* The frontends apply a savestate to an already-running core. Loading one straight after mCoreLoadFile froze this
   * build (LY pinned, no frames advanced), so run a couple of frames first. */
  for (int i = 0; i < 2; i++) core->runFrame(core);
  fprintf(stderr, "rom loaded\n"); fflush(stderr);

  /* JOYP plumbing check: set a key, select the direction group the way the game does, and read the register back. This
   * proves whether the mask we hand the core is what the game would see on the bus, independent of game logic. */
  if (!strcmp(statepath, "joyp")) {
    struct { uint32_t keys; uint8_t select; const char* label; } cases[] = {
      {1u << GB_KEY_A, 0x10, "A (button group)"},
      {1u << GB_KEY_LEFT, 0x20, "LEFT (direction group)"},
      {1u << GB_KEY_RIGHT, 0x20, "RIGHT (direction group)"},
      {1u << GB_KEY_DOWN, 0x20, "DOWN (direction group)"},
      {1u << GB_KEY_UP, 0x20, "UP (direction group)"},
    };
    for (unsigned i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
      core->setKeys(core, cases[i].keys);
      core->busWrite8(core, 0xFF00, cases[i].select);
      uint8_t v = core->busRead8(core, 0xFF00);
      fprintf(stderr, "%-24s keys=%02X joyp_sel=%02X -> JOYP=%02X (low nibble %X)\n",
              cases[i].label, cases[i].keys, cases[i].select, v, v & 0xF);
    }
    return 0;
  }

  if (!isLog && strcmp(statepath, "-") != 0) {
  FILE* sf = fopen(statepath, "rb");
  if (!sf) { fprintf(stderr, "cannot open state\n"); return 1; }
  fseek(sf, 0, SEEK_END);
  long sz = ftell(sf);
  fseek(sf, 0, SEEK_SET);
  void* st = malloc(sz);
  if (fread(st, 1, sz, sf) != (size_t)sz) { fprintf(stderr, "short read\n"); return 1; }
  fclose(sf);
  if (!core->loadState(core, st)) { fprintf(stderr, "loadState failed (%ld bytes)\n", sz); return 1; }
  free(st);
  fprintf(stderr, "state loaded (%ld bytes); running %d frames\n", sz, frames); fflush(stderr);

  /* JOYP_TEST: does setKeys still reach the bus AFTER a state was loaded? The earlier probe only ran on a freshly
   * created core, where it passed - if deserialisation clobbers gb->keySource, input works from boot and dies on every
   * loaded state, which is exactly the symptom. */
  if (getenv("JOYP_TEST")) {
    core->setKeys(core, 1u << GB_KEY_LEFT);
    core->busWrite8(core, 0xFF00, 0x20);
    fprintf(stderr, "after loadState: LEFT -> JOYP=%02X (bit1 low means pressed)\n",
            core->busRead8(core, 0xFF00));
    /* interrupt and PPU health: a game parked in a VBlank wait loop forever means the IRQ never arrives */
    unsigned char sbuf[0x11800];
    for (int i = 0; i < 8; i++) {
      core->runFrame(core);
      core->saveState(core, sbuf);
      unsigned pc = sbuf[32 + 10] | (sbuf[32 + 11] << 8);
      fprintf(stderr, "  f%d IE=%02X IF=%02X LY=%02X PC=%04X\n", i,
              core->busRead8(core, 0xFFFF), core->busRead8(core, 0xFF0F),
              core->busRead8(core, 0xFF44), pc);
    }
    return 0;
  }
  } else {
    fprintf(stderr, "no state; running %d frames from boot\n", frames); fflush(stderr);
  }
  }

  /* PULSE=1 releases the key on odd frames. Some engines latch a direction only on a release-to-press edge, so a
   * continuously held key can look "already down" and be ignored entirely. */
  int pulse = getenv("PULSE") != NULL;
  /* STATE_DUMP=1 writes the raw 0x11800 state next to each screenshot. That is what turns a run into readable text:
   * the picture shows one screen, the state carries VRAM/WRAM so every tile can be matched against the ROM's font
   * (work/slot2_analyze.py), which is how the battle labels were decoded in the first place. STATE_EVERY overrides the
   * 10-frame dump interval, so a label that lives for a few frames is not missed. */
  int stateDump = getenv("STATE_DUMP") != NULL;
  int stateEvery = 10;
  if (getenv("STATE_EVERY")) stateEvery = atoi(getenv("STATE_EVERY"));
  if (stateEvery < 1) stateEvery = 1;
  /* SHOT_EVERY=1 captures every frame, for blink/cursor-phase work where a 10-frame sample misses the
   * visible phase entirely. */
  int shotEvery = 10;
  if (getenv("SHOT_EVERY")) shotEvery = atoi(getenv("SHOT_EVERY"));
  if (shotEvery < 1) shotEvery = 1;
  for (int f = 0; f < frames; f++) {
    uint32_t keys = 0;
    for (int a = 5; a < argc; a++) {
      int lo, hi;
      char name[16];
      if (sscanf(argv[a], "%d:%d:%15s", &lo, &hi, name) == 3 && f >= lo && f < hi)
        keys |= key_bit(name);
    }
    if (pulse && (f & 1)) keys = 0;
    core->setKeys(core, keys);
    if (f == 0) { fprintf(stderr, "first frame...\n"); fflush(stderr); }
    core->runFrame(core);
    if (f == 0) { fprintf(stderr, "first frame ok\n"); fflush(stderr); }
    if (getenv("PC_EVERY")) {
      static unsigned char pbuf[0x11800];
      if (core->saveState(core, pbuf)) {
        unsigned pc = pbuf[32 + 10] | (pbuf[32 + 11] << 8);
        fprintf(stderr, "F%d pc=%04X\n", f, pc);
      }
    }
    if (f % shotEvery == 0 || f == frames - 1) {
      /* Let the core write its own PNG. Copying my own video buffer produced frames that were byte-identical across two
       * different ROMs, i.e. it was not the buffer the core renders into. */
      char path[512];
      snprintf(path, sizeof(path), "%s_%04d.png", prefix, f);
      struct VFile* vf = VFileOpen(path, O_WRONLY | O_CREAT | O_TRUNC);
      if (vf) {
        mCoreTakeScreenshotVF(core, vf);
        vf->close(vf);
      }
      fprintf(stderr, "frame %d -> %s (vram00=%02X ly=%02X div=%02X scx=%02X scy=%02X)\n", f, path,
              core->busRead8(core, 0x8000), core->busRead8(core, 0xFF44),
              core->busRead8(core, 0xFF04), core->busRead8(core, 0xFF43),
              core->busRead8(core, 0xFF42));
      /* All 40 sprites, not just the first four: the player may not be in slots 0-1, and assuming it was is how the
       * earlier "no movement" conclusion could be wrong. */
      fprintf(stderr, "   oam:");
      for (int i = 0; i < 40; i++) {
        unsigned y = core->busRead8(core, 0xFE00 + i * 4);
        unsigned x = core->busRead8(core, 0xFE01 + i * 4);
        unsigned t = core->busRead8(core, 0xFE02 + i * 4);
        if (y || x || t) fprintf(stderr, " %d:%02X,%02X,%02X", i, y, x, t);
      }
      /* PC through a saved state: struct GBCore is private to core.c, but the serialized layout is stable and offsetof
       * said cpu starts at 32 with sp at +8 and pc at +10. A PC pinned to one address means a hang, not a lost key. */
      {
        static unsigned char sbuf[0x11800];
        if (core->saveState(core, sbuf)) {
          unsigned pc = sbuf[32 + 10] | (sbuf[32 + 11] << 8);
          fprintf(stderr, "   pc:%04X\n", pc);
        } else {
          fprintf(stderr, "\n");
        }
      }
      fflush(stderr);
    }
    if (stateDump && (f % stateEvery == 0 || f == frames - 1)) {
      static unsigned char dbuf[0x11800];
      if (core->saveState(core, dbuf)) {
        char spath[512];
        snprintf(spath, sizeof(spath), "%s_%04d.st", prefix, f);
        FILE* df = fopen(spath, "wb");
        if (df) { fwrite(dbuf, 1, sizeof(dbuf), df); fclose(df); }
      }
    }
  }
  printf("done\n");
  return 0;
}
