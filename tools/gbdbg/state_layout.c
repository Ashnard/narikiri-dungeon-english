/* state_layout.c: print the byte offsets of the GB savestate fields.
 *
 * Hand-counting the struct is error-prone (audio structs with array members), and getting it wrong would have me
 * diffing the audio buffer instead of WRAM. The compiler knows.
 */
#include <mgba/internal/gb/serialize.h>
#include <stdio.h>
#include <stddef.h>

int main(void) {
  printf("sizeof=%zu\n", sizeof(struct GBSerializedState));
  printf("cpu=%zu\n", offsetof(struct GBSerializedState, cpu));
  printf("oam=%zu\n", offsetof(struct GBSerializedState, oam));
  printf("io=%zu\n", offsetof(struct GBSerializedState, io));
  printf("hram=%zu\n", offsetof(struct GBSerializedState, hram));
  printf("vram=%zu\n", offsetof(struct GBSerializedState, vram));
  printf("wram=%zu\n", offsetof(struct GBSerializedState, wram));
  printf("GB_SIZE_VRAM=%d GB_SIZE_WORKING_RAM=%d\n", GB_SIZE_VRAM, GB_SIZE_WORKING_RAM);
  return 0;
}
