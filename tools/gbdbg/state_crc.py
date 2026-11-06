#!/usr/bin/env python3
"""state_crc.py: which ROM was a savestate actually made with?

mGBA stores the cartridge CRC32 in the savestate header (offset 4, little endian). If it matches neither of the builds on
disk, the state is being loaded into the wrong cartridge - the game code then disagrees with the saved data, which looks
exactly like a frozen player.

    python3 state_crc.py STATE.ss1 [ROM ...]
"""
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import subprocess


def main():
    state = sys.argv[1]
    out = Path('/tmp/_crc.bin')
    subprocess.run([sys.executable, str(Path(__file__).with_name('extract_state.py')), state, str(out)],
                   check=True, stdout=subprocess.DEVNULL)
    data = out.read_bytes()
    stamp = int.from_bytes(data[4:8], 'little')
    magic = int.from_bytes(data[0:4], 'little')
    print(f"{state}: versionMagic={magic:#010X} romCrc32={stamp:#010X}")
    model = data[8]
    print(f"  model byte {model}  title={data[16:32].tobytes() if False else bytes(data[16:32])!r}")

    candidates = sys.argv[2:] or [
        '/path/to/repo/build/topnd_en.gbc',
        '/path/to/workspace/work/topnd_en_final.gbc',
        '/path/to/workspace/rom/Tales of Phantasia - Narikiri Dungeon (Japan).gbc',
    ]
    for rom in candidates:
        try:
            c = zlib.crc32(Path(rom).read_bytes()) & 0xFFFFFFFF
        except FileNotFoundError:
            continue
        mark = '  <== MATCH' if c == stamp else ''
        print(f"  {c:#010X}  {rom}{mark}")


if __name__ == '__main__':
    main()
