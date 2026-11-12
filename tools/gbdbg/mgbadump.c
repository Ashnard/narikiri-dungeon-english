/* mgbadump.c: load a ROM + mGBA GB savestate and print bus memory ranges.
 *
 * Usage:
 *   mgbadump ROM STATE ADDR:LEN[,ADDR:LEN...]
 *
 * Addresses are CPU addresses read through the core's bus (so 0x9800 is the BG map,
 * 0xC000-0xDFFF is the selected WRAM bank, 0x8000-0x9FFF is VRAM).
 */
#include <mgba/core/core.h>
#include <mgba/core/interface.h>
#include <mgba/gb/core.h>
#include <mgba-util/vfs.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char** argv) {
  if (argc < 4) {
    fprintf(stderr, "usage: %s ROM STATE ADDR:LEN[,ADDR:LEN...]\n", argv[0]);
    return 2;
  }
  struct mCore* core = GBCoreCreate();
  if (!core) return 1;
  mCoreInitConfig(core, "sdl");
  if (!core->init(core)) return 1;
  static color_t framebuf[256 * 256];
  unsigned vw = 0, vh = 0;
  core->desiredVideoDimensions(core, &vw, &vh);
  core->setVideoBuffer(core, framebuf, 256);
  if (!mCoreLoadFile(core, argv[1])) return 1;
  core->reset(core);
  FILE* sf = fopen(argv[2], "rb");
  if (!sf) { fprintf(stderr, "cannot open %s\n", argv[2]); return 1; }
  fseek(sf, 0, SEEK_END);
  long sz = ftell(sf);
  fseek(sf, 0, SEEK_SET);
  void* st = malloc(sz);
  if (fread(st, 1, sz, sf) != (size_t) sz) return 1;
  fclose(sf);
  if (!core->loadState(core, st)) { fprintf(stderr, "loadState failed\n"); return 1; }
  free(st);
  /* GB savestates restore the video registers lazily; one frame materialises the VRAM view. */
  core->runFrame(core);

  const char* poke = getenv("POKE");
  if (poke && *poke) {
    char* copy = strdup(poke);
    for (char* part = strtok(copy, ","); part; part = strtok(NULL, ",")) {
      char* colon = strchr(part, ':');
      if (!colon) continue;
      *colon = 0;
      unsigned addr = (unsigned) strtoul(part, NULL, 16);
      const char* hex = colon + 1;
      for (unsigned i = 0; hex[i] && hex[i + 1]; i += 2) {
        char b[3] = { hex[i], hex[i + 1], 0 };
        core->busWrite8(core, addr + i / 2, (uint8_t) strtoul(b, NULL, 16));
      }
    }
    free(copy);
  }
  int frames = getenv("FRAMES") ? atoi(getenv("FRAMES")) : 1;
  for (int i = 0; i < frames; i++) core->runFrame(core);
  const char* shot = getenv("SHOT");
  if (shot && *shot) {
    struct VFile* vf = VFileOpen(shot, O_WRONLY | O_CREAT | O_TRUNC);
    if (vf) { mCoreTakeScreenshotVF(core, vf); vf->close(vf); }
  }

  printf("SVBK=%02X LCDC=%02X SCX=%02X SCY=%02X WX=%02X WY=%02X\n",
         core->busRead8(core, 0xFF70), core->busRead8(core, 0xFF40),
         core->busRead8(core, 0xFF43), core->busRead8(core, 0xFF42),
         core->busRead8(core, 0xFF4B), core->busRead8(core, 0xFF4A));

  char* spec = strdup(argv[3]);
  for (char* part = strtok(spec, ","); part; part = strtok(NULL, ",")) {
    unsigned addr = 0, len = 0;
    if (sscanf(part, "%x:%x", &addr, &len) != 2) continue;
    printf("%04X:", addr);
    for (unsigned i = 0; i < len; i++) {
      if (i && !(i % 32)) printf("\n%04X:", addr + i);
      printf(" %02X", core->busRead8(core, addr + i));
    }
    printf("\n");
  }
  free(spec);
  core->deinit(core);
  return 0;
}
