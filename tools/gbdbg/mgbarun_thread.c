/* mgbarun_thread.c: headless libmgba runner driven through mCoreThread, the same path the Qt frontend uses.
 *
 * The single-threaded runner (mgbarun.c) demonstrably did not reproduce movement that real mGBA shows on the same
 * savestate, while its key mask was verified on the bus (JOYP read back ED with LEFT held, also after loadState). The
 * remaining difference is execution: the frontend never calls core->runFrame itself, it hands the core to mCoreThread
 * and applies keys from the thread's frame callback. This runner does exactly that.
 *
 *   mgbarun_thread ROM STATE FRAMES OUTPREFIX [first:last:MASK,...]
 */
#include <mgba/core/core.h>
#include <mgba/core/interface.h>
#include <mgba/core/thread.h>
#include <mgba/gb/core.h>
#include <mgba-util/vfs.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

struct Schedule {
  int lo, hi;
  uint32_t mask;
};

static struct {
  int frames;
  int target;
  const char* prefix;
  struct Schedule sched[16];
  int nsched;
  int pulse;
  volatile int done;
} g;

static void shot(struct mCore* core, int f) {
  char path[512];
  snprintf(path, sizeof(path), "%s_%04d.png", g.prefix, f);
  struct VFile* vf = VFileOpen(path, O_WRONLY | O_CREAT | O_TRUNC);
  if (!vf) return;
  mCoreTakeScreenshotVF(core, vf);
  vf->close(vf);
  fprintf(stderr, "frame %d -> %s\n", f, path);
  fflush(stderr);
}

static void frame_cb(struct mCoreThread* ctx) {
  uint32_t keys = 0;
  for (int i = 0; i < g.nsched; i++) {
    if (g.frames >= g.sched[i].lo && g.frames < g.sched[i].hi) keys |= g.sched[i].mask;
  }
  if (g.pulse && (g.frames & 1)) keys = 0;
  ctx->core->setKeys(ctx->core, keys);
  if (g.frames % 10 == 0 || g.frames == g.target - 1) shot(ctx->core, g.frames);
  ++g.frames;
  if (g.frames >= g.target) {
    mCoreThreadInterruptFromThread(ctx);
    g.done = 1;
  }
}

int main(int argc, char** argv) {
  if (argc < 5) {
    fprintf(stderr, "usage: %s ROM STATE FRAMES OUTPREFIX [first:last:MASK,...]\n", argv[0]);
    return 2;
  }
  const char* rom = argv[1];
  const char* statepath = argv[2];
  g.target = atoi(argv[3]);
  g.prefix = argv[4];
  g.pulse = getenv("PULSE") != NULL;

  for (int a = 5; a < argc && g.nsched < 16; a++) {
    char mask[32];
    if (sscanf(argv[a], "%d:%d:%31s", &g.sched[g.nsched].lo, &g.sched[g.nsched].hi, mask) == 3) {
      g.sched[g.nsched].mask = (uint32_t) strtoul(mask, NULL, 0);
      g.nsched++;
    }
  }

  struct mCore* core = GBCoreCreate();
  if (!core) { fprintf(stderr, "no core\n"); return 1; }
  mCoreInitConfig(core, "sdl");
  /* These ROMs are CGB-compatible (header flag 0x80), which lands in mGBA's "hybrid" case. With no model key set the
   * core falls back to its default, and the boot colours came out pale compared with the real frontend - a sign the
   * game was not running in the same mode. Pin the models the way the frontend's defaults do. */
  mCoreConfigSetValue(&core->config, "cgb.hybridModel", "CGB");
  mCoreConfigSetValue(&core->config, "cgb.model", "CGB");
  mCoreConfigSetValue(&core->config, "gb.model", "DMG");
  if (!core->init(core)) { fprintf(stderr, "init failed\n"); return 1; }
  static color_t framebuf[256 * 256];
  core->setVideoBuffer(core, framebuf, 256);
  if (!mCoreLoadFile(core, rom)) { fprintf(stderr, "cannot load rom\n"); return 1; }
  core->reset(core);

  struct mCoreThread thread = {0};
  thread.core = core;
  thread.frameCallback = frame_cb;
  /* No audio device here, so the thread's audio sync blocks after a few frames (the first threaded run managed 4 frames
   * in 90 s). Turning audio sync off lets the thread free-run. */
  mCoreConfigSetIntValue(&core->config, "audioSync", 0);
  core->setAudioBufferSize(core, 0);

  /* The state must be applied AFTER the thread has started: mCoreThreadStart resets the core, so a state loaded before it
   * is silently thrown away (the first attempt did exactly that and just booted the game from scratch). The frontend
   * defers state loading to a reset action for the same reason. */
  if (!mCoreThreadStart(&thread)) { fprintf(stderr, "thread start failed\n"); return 1; }

  if (strcmp(statepath, "-") != 0) {
    mCoreThreadInterrupt(&thread);
    usleep(300000);

    FILE* f = fopen(statepath, "rb");
    if (!f) { fprintf(stderr, "cannot open state\n"); return 1; }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    void* st = malloc(sz);
    if (fread(st, 1, sz, f) != (size_t) sz) { fprintf(stderr, "short read\n"); return 1; }
    fclose(f);
    int ok = core->loadState(core, st);
    free(st);
    fprintf(stderr, "loadState after start: %s (%ld bytes)\n", ok ? "ok" : "FAILED", sz);
    mCoreThreadContinue(&thread);
  }

  /* An interrupted thread stays "active" until it is ended, so waiting on IsActive never returns. Wait for the frame
   * callback to signal completion, then end and join. */
  while (!g.done) usleep(1000);
  mCoreThreadEnd(&thread);
  mCoreThreadJoin(&thread);
  fprintf(stderr, "done after %d frames\n", g.frames);
  return 0;
}
