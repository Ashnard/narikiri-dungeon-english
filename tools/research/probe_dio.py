"""probe_dio.py: walk to Dio's room, open chests, and capture the text that appears.

Rather than guessing which ROM strings are the chest messages, this drives the game there and screenshots each step, so
the Japanese shown on screen can be matched back to an address afterwards.

    python -X utf8 tools/research/probe_dio.py --state work/repro/after_intro.state
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
sys.path.insert(0, str(ROOT / "tools"))

import nd  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402

OUT = ROOT / "work" / "dio"


def walk(pb, button, frames):
    pb.button_press(button.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(button.upper())
    for _ in range(6):
        pb.tick(1, True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(ROOT / "build" / "topnd_en.gbc"),
                    help="default is the English build: nd.new_emulator() defaults to the Japanese dump")
    ap.add_argument("--state", default=str(ROOT / "work" / "repro" / "after_intro.state"))
    ap.add_argument("--down", type=int, default=4)
    ap.add_argument("--left", type=int, default=10)
    ap.add_argument("--a-presses", type=int, default=12)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(Path(args.rom))
    with open(args.state, "rb") as fh:
        pb.load_state(fh)

    glyph_trace = []

    def trace_glyph(_):
        ptr = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
        glyph_trace.append({
            "frame": pb.frame_count,
            "bank": pb.memory[0xC706],
            "pointer": f"{ptr:04X}",
            "code": int(pb.register_file.B),
            "vwf_active": pb.memory[harness.PAGE_ACTIVE],
            "line": pb.memory[harness.LINE],
            "pen": pb.memory[harness.PEN],
        })

    pb.hook_register(5, 0x40BB, trace_glyph, None)

    for _ in range(args.down):
        walk(pb, "down", 18)
    for _ in range(args.left):
        walk(pb, "left", 18)
    pb.screen.image.save(OUT / "01_room.png")
    print("room captured")

    for i in range(args.a_presses):
        nd.press(pb, "a")
        for _ in range(20):
            pb.tick(1, True)
        pb.screen.image.save(OUT / f"02_a{i:02d}.png")
        std = float(np.asarray(pb.screen.ndarray).std())
        recent = glyph_trace[-40:]
        active_count = sum(1 for event in recent if event["vwf_active"] == 0x5A)
        print(f"  A press {i}: std={std:.1f}, glyphs={len(recent)}, vwf_glyphs={active_count}")

    (OUT / "vwf_glyph_trace.json").write_text(json.dumps(glyph_trace, indent=2), encoding="utf-8")

    pb.stop(save=False)


if __name__ == "__main__":
    main()
