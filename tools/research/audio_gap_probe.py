"""audio_gap_probe.py: play dialogue pages with PyBoy sound emulation and fail on silent frames.

The VWF renderer keeps its state in WRAM bank 2 while the game's VBlank sound driver reads bank 1.
A hook that re-enables interrupts before restoring WRAM bank 1 lets the sound driver read bank-2
bytes, clear NR51 and silence the music for several frames at every dialogue page (RC6).

    python -X utf8 tools/research/audio_gap_probe.py
    python -X utf8 tools/research/audio_gap_probe.py --rom build/topnd_en_rc6.gbc
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "research"), str(ROOT / "work" / "pylibs")]
import nd  # noqa: E402
from pyboy import PyBoy  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROOT / "build" / "topnd_en_vwf.gbc")
    parser.add_argument("--pages", type=int, default=5)
    parser.add_argument("--warm", type=int, default=3200)
    parser.add_argument("--threshold", type=float, default=0.5, help="frame RMS below this counts as silence")
    args = parser.parse_args()

    rms: list[float] = []
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        rom = Path(tmp) / "probe.gbc"
        shutil.copyfile(args.rom, rom)      # no .gbc.ram sidecar: every run is a cold boot
        pb = PyBoy(str(rom), window="null", sound_emulated=True)
        pb.set_emulation_speed(0)

        def tick(n: int = 1) -> None:
            for _ in range(n):
                pb.tick(1, False)
                buf = np.asarray(pb.sound.ndarray, dtype=np.float32).mean(axis=1)
                rms.append(float(np.sqrt((buf * buf).mean())) if len(buf) else 0.0)

        def settle(max_rounds: int = 100, step: int = 5, need: int = 4):
            prev, stable, cur = None, 0, None
            for _ in range(max_rounds):
                tick(step)
                cur = nd.text_tiles(pb)
                if cur is not None and cur == prev:
                    stable += 1
                    if stable >= need:
                        return cur
                else:
                    stable = 0
                prev = cur
            return cur

        def press(key: str, hold: int = 6, wait: int = 0) -> None:
            pb.button_press(key)
            tick(hold)
            pb.button_release(key)
            tick(wait)

        try:
            tick(args.warm)
            press("start", 6, 30)
            settle()
            press("a", 6, 30)
            settle()
            tick(60)
            start = len(rms)               # first dialogue box is visible and stable
            for _ in range(args.pages):
                before = nd.text_tiles(pb)
                press("a", 6, 0)
                for _ in range(200):
                    tick(5)
                    cur = nd.text_tiles(pb)
                    if cur is not None and cur != before:
                        break
                settle()
                tick(60)
                if nd.text_tiles(pb) is None:
                    break
        finally:
            pb.stop(save=False)

    runs: list[tuple[int, int, int]] = []
    run_start = None
    quiet_frames = 0
    for i in range(start, len(rms)):
        quiet = rms[i] < args.threshold
        quiet_frames += quiet
        if quiet and run_start is None:
            run_start = i
        elif not quiet and run_start is not None:
            runs.append((run_start, i, i - run_start))
            run_start = None
    if run_start is not None:
        runs.append((run_start, len(rms), len(rms) - run_start))
    print(f"{args.rom.name}: {len(rms) - start} frames after the first box, "
          f"{quiet_frames} silent, runs (start, end, frames): {runs}")
    return 1 if quiet_frames else 0


if __name__ == "__main__":
    raise SystemExit(main())
