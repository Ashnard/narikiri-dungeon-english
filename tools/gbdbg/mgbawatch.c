/* mgbawatch.c: headless libmgba runner with a write/read watchpoint.
 *
 * Usage:
 *   mgbawatch ROM FRAMES OUTPREFIX [first:last:KEY,...]
 * Environment:
 *   SAVE=path          battery save to load after reset
 *   WATCH=HEXADDR      watch address (default 0xC693)
 *   WATCH_TYPE=write|read|rw (default write)
 *   WATCH_LIMIT=N      stop after N hits (default 8)
 *   STATE_DUMP=1, STATE_EVERY=N as in mgbarun
 *
 * The debugger is attached after the save is loaded. The watchpoint callback prints PC/SP/HL/BC/DE
 * for every hit. This is the missing capability PyBoy does not expose.
 */
#include <mgba/core/core.h>
#include <mgba/core/interface.h>
#include <mgba/debugger/debugger.h>
#include <mgba/gb/core.h>
#include <mgba/internal/gb/input.h>
#include <mgba-util/vfs.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static struct mCore* core;
static color_t framebuf[256 * 256];
static int hits = 0;
static int hitLimit = 8;
static uint32_t watchAddr = 0xC693;
static const char* outPrefix = "watch";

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

static uint32_t key_bit(const char* name) {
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

static uint32_t reg(const char* name) {
  uint32_t v = 0;
  if (core && core->readRegister) core->readRegister(core, name, &v);
  return v;
}

static void onEntered(struct mDebuggerPlatform* p, enum mDebuggerEntryReason reason, struct mDebuggerEntryInfo* info) {
  if (reason == DEBUGGER_ENTER_BREAKPOINT) {
    static unsigned char sb[0x11800];
    unsigned bank = 0, wbank = 0;
    if (core->saveState(core, sb)) { bank = sb[0x168] | (sb[0x169] << 8); wbank = sb[0x16A]; }
    printf("BREAK pc=%04X bank=%02X wram=%02X sp=%04X hl=%04X de=%04X bc=%04X af=%04X\n",
           (unsigned) reg("pc"), bank, wbank, (unsigned) reg("sp"), (unsigned) reg("hl"),
           (unsigned) reg("de"), (unsigned) reg("bc"), (unsigned) reg("af"));
    unsigned sp = (unsigned) reg("sp");
    if (sp >= 0xC000 && sp < 0xE000) {
      unsigned base = 0x4400 + (sp - 0xC000);
      printf("  stack:");
      for (int j = 0; j < 5; j++) printf(" %04X", sb[base + j * 2] | (sb[base + j * 2 + 1] << 8));
      printf("\n");
    }
    fflush(stdout);
    exit(0);
  }
  if (reason != DEBUGGER_ENTER_WATCHPOINT) return;
  if (hits >= hitLimit) return;
  if (info->type.wp.newValue == info->type.wp.oldValue) return;
  const char* want = getenv("WATCH_NEW");
  if (want && *want && info->type.wp.newValue != (unsigned) strtoul(want, NULL, 16)) return;
  static unsigned char sbuf[0x11800];
  unsigned bank = 0, wbank = 0;
  if (core->saveState(core, sbuf)) {
    bank = sbuf[0x168] | (sbuf[0x169] << 8);
    wbank = sbuf[0x16A];
  }
  printf("HIT %d addr=%04X old=%02X new=%02X pc=%04X bank=%02X wram=%02X sp=%04X hl=%04X bc=%04X de=%04X af=%04X\n",
         hits, (unsigned) info->address,
         (unsigned) info->type.wp.oldValue, (unsigned) info->type.wp.newValue,
         (unsigned) reg("pc"), bank, wbank, (unsigned) reg("sp"), (unsigned) reg("hl"),
         (unsigned) reg("bc"), (unsigned) reg("de"), (unsigned) reg("af"));
  unsigned sp = (unsigned) reg("sp");
  if (sp >= 0xC000 && sp < 0xE000) {
    unsigned base = 0x4400 + (sp - 0xC000);
    printf("  stack:");
    for (int j = 0; j < 5; j++) {
      unsigned a = base + j * 2;
      if (a + 1 < sizeof(sbuf)) printf(" %04X", sbuf[a] | (sbuf[a + 1] << 8));
    }
    printf("\n");
  }
  fflush(stdout);
  char path[512];
  snprintf(path, sizeof(path), "%s_hit%d.png", outPrefix, hits);
  struct VFile* vf = VFileOpen(path, O_WRONLY | O_CREAT | O_TRUNC);
  if (vf) { mCoreTakeScreenshotVF(core, vf); vf->close(vf); }
  hits++;
  if (hits >= hitLimit) {
    printf("watchpoint limit reached\n");
    fflush(stdout);
    exit(0);
  }
  /* mDebuggerEnter set PAUSED; keep the core running for further hits. */
  if (p && p->p) p->p->state = DEBUGGER_RUNNING;
}

int main(int argc, char** argv) {
  if (argc < 4) {
    fprintf(stderr, "usage: %s ROM FRAMES OUTPREFIX [first:last:KEY,...]\n", argv[0]);
    return 2;
  }
  const char* rom = argv[1];
  int frames = atoi(argv[2]);
  outPrefix = argv[3];
  if (getenv("WATCH")) watchAddr = (uint32_t) strtoul(getenv("WATCH"), NULL, 16);
  if (getenv("WATCH_LIMIT")) hitLimit = atoi(getenv("WATCH_LIMIT"));

  core = GBCoreCreate();
  if (!core) { fprintf(stderr, "no core\n"); return 1; }
  mCoreInitConfig(core, "sdl");
  if (!core->init(core)) { fprintf(stderr, "init failed\n"); return 1; }
  unsigned vw = 0, vh = 0;
  core->desiredVideoDimensions(core, &vw, &vh);
  fprintf(stderr, "video %ux%u\n", vw, vh);
  core->setVideoBuffer(core, framebuf, 256);
  if (!mCoreLoadFile(core, rom)) { fprintf(stderr, "cannot load rom\n"); return 1; }
  core->reset(core);
  for (int i = 0; i < 2; i++) core->runFrame(core);
  const char* save = getenv("SAVE");
  if (save && *save) {
    if (!mCoreLoadSaveFile(core, save, false)) fprintf(stderr, "save load failed: %s\n", save);
    else fprintf(stderr, "save loaded: %s\n", save);
    for (int i = 0; i < 2; i++) core->runFrame(core);
  }
  const char* statePath = getenv("STATE");
  if (statePath && *statePath) {
    FILE* sf = fopen(statePath, "rb");
    if (!sf) { fprintf(stderr, "cannot open state %s\n", statePath); return 1; }
    fseek(sf, 0, SEEK_END); long sz = ftell(sf); fseek(sf, 0, SEEK_SET);
    void* st = malloc(sz);
    if (fread(st, 1, sz, sf) != (size_t) sz) { fprintf(stderr, "short state read\n"); return 1; }
    fclose(sf);
    if (!core->loadState(core, st)) { fprintf(stderr, "loadState failed (%ld)\n", sz); return 1; }
    free(st);
    fprintf(stderr, "state loaded: %s (%ld bytes)\n", statePath, sz);
    if (getenv("DUMP")) {
      static unsigned char db[0x11800];
      if (core->saveState(core, db)) {
        unsigned pc = db[0x2A] | (db[0x2B] << 8);
        unsigned sp = db[0x28] | (db[0x29] << 8);
        unsigned bank = db[0x168] | (db[0x169] << 8);
        printf("STATE pc=%04X sp=%04X bank=%02X hl=%02X%02X de=%02X%02X bc=%02X%02X af=%02X%02X\n",
               pc, sp, bank, db[0x26], db[0x27], db[0x24], db[0x25], db[0x22], db[0x23], db[0x20], db[0x21]);
        printf("STACK:");
        for (int j = 0; j < 8; j++) {
          unsigned a = 0x4400 + (sp - 0xC000) + j * 2;
          if (a + 1 < sizeof(db)) printf(" %04X", db[a] | (db[a + 1] << 8));
        }
        printf("\n");
        fflush(stdout);
      }
    }
    for (int i = 0; i < 2; i++) core->runFrame(core);
  }

#ifdef USE_DEBUGGERS
  struct mDebugger dbg;
  memset(&dbg, 0, sizeof(dbg));
  mDebuggerAttach(&dbg, core);
  if (!dbg.platform) { fprintf(stderr, "no debugger platform\n"); return 1; }
  dbg.platform->entered = onEntered;
  struct mWatchpoint wp;
  memset(&wp, 0, sizeof(wp));
  wp.address = watchAddr;
  wp.segment = -1;
  wp.type = WATCHPOINT_WRITE;
  const char* wt = getenv("WATCH_TYPE");
  if (wt && !strcmp(wt, "read")) wp.type = WATCHPOINT_READ;
  if (wt && !strcmp(wt, "rw")) wp.type = WATCHPOINT_RW;
  /* Only arm the watchpoint when WATCH is set. Every hit enters the debugger, which pauses the core, and the
   * callback resumes it - so with a watchpoint armed the game only advances on hits. Leaving it unarmed lets the
   * same binary drive the game from boot and dump states/screenshots (that is how a run is replayed for a watch). */
  if (getenv("WATCH")) {
    ssize_t id = dbg.platform->setWatchpoint(dbg.platform, &wp);
    fprintf(stderr, "watchpoint %04X type=%d id=%ld\n", watchAddr, wp.type, (long) id);
  } else {
    fprintf(stderr, "no watchpoint (WATCH unset): running free\n");
  }
  const char* br = getenv("BREAK");
  if (br && *br) {
    struct mBreakpoint bp;
    memset(&bp, 0, sizeof(bp));
    bp.address = (uint32_t) strtoul(br, NULL, 16);
    bp.segment = -1;
    bp.type = BREAKPOINT_HARDWARE;
    ssize_t bid = dbg.platform->setBreakpoint(dbg.platform, &bp);
    fprintf(stderr, "breakpoint %04X id=%ld\n", bp.address, (long) bid);
    dbg.state = DEBUGGER_RUNNING;
  }
#else
  fprintf(stderr, "built without USE_DEBUGGERS\n");
#endif

  int pulse = getenv("PULSE") != NULL;
  int stateDump = getenv("STATE_DUMP") != NULL;
  int stateEvery = 10;
  if (getenv("STATE_EVERY")) stateEvery = atoi(getenv("STATE_EVERY"));
  for (int f = 0; f < frames; f++) {
    uint32_t keys = 0;
    for (int a = 4; a < argc; a++) {
      int lo, hi; char name[16];
      if (sscanf(argv[a], "%d:%d:%15s", &lo, &hi, name) == 3 && f >= lo && f < hi) keys |= key_bit(name);
    }
    if (pulse && (f & 1)) keys = 0;
    core->setKeys(core, keys);
    core->runFrame(core);
    if (f % 10 == 0 || f == frames - 1) {
      char path[512];
      snprintf(path, sizeof(path), "%s_%04d.png", outPrefix, f);
      struct VFile* vf = VFileOpen(path, O_WRONLY | O_CREAT | O_TRUNC);
      if (vf) { mCoreTakeScreenshotVF(core, vf); vf->close(vf); }
      fprintf(stderr, "frame %d pc=%04X ly=%02X\n", f, (unsigned) reg("pc"), core->busRead8(core, 0xFF44));
      fflush(stderr);
    }
    if (stateDump && (f % stateEvery == 0 || f == frames - 1)) {
      static unsigned char dbuf[0x11800];
      if (core->saveState(core, dbuf)) {
        char spath[512];
        snprintf(spath, sizeof(spath), "%s_%04d.st", outPrefix, f);
        FILE* df = fopen(spath, "wb");
        if (df) { fwrite(dbuf, 1, sizeof(dbuf), df); fclose(df); }
      }
    }
  }
  printf("done, hits=%d\n", hits);
  return 0;
}
