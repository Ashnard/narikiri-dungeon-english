"""Map reachable house tiles and save natural dialogue-trigger checkpoints."""
import argparse
import hashlib
import json
import sys
from collections import deque
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/research"))
import nd

ROM = ROOT / "build/topnd_en_vwf.gbc"
OUT = ROOT / "work/vwf/house_exploration"
START = ROOT / "work/vwf/cold_story_naming_final/final.state"


def save(pb):
    buf = BytesIO()
    pb.save_state(buf)
    return buf.getvalue()


def position(pb):
    # The first OAM object is the walking character in this scene. Use the
    # scroll as well so positions remain distinct as the camera moves.
    return ((int(pb.memory[0xFE01]) - 8 + int(pb.memory[0xFF43])) % 256,
            (int(pb.memory[0xFE00]) - 16 + int(pb.memory[0xFF42])) % 256)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", type=Path, default=START)
    parser.add_argument("--tag", default="initial")
    args = parser.parse_args()
    out = OUT / args.tag
    out.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(ROM)
    triggers = {}
    try:
        with args.state.open("rb") as f:
            pb.load_state(f)
        queue = deque([(save(pb), "")])
        visited = {position(pb)}
        while queue and len(visited) <= 400:
            state, path = queue.popleft()
            for key, letter in (("up", "U"), ("down", "D"), ("left", "L"), ("right", "R")):
                pb.load_state(BytesIO(state))
                pb.button_press(key)
                pb.tick(16, False)
                pb.button_release(key)
                pb.tick(16, False)
                state_value = int(pb.memory[0xFFD4])
                if state_value not in (0,):
                    for _ in range(500):
                        if pb.memory[0xFFD4] in (1, 8):
                            break
                        pb.tick(1, False)
                    bank = int(pb.memory[0xC706])
                    ptr = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
                    label = f"{bank:02X}_{ptr:04X}_{int(pb.memory[0xFFD4]):02X}"
                    if label not in triggers:
                        pb.tick(1, True)
                        pb.screen.image.save(out / f"{label}.png")
                        (out / f"{label}.state").write_bytes(save(pb))
                        triggers[label] = {"path": path + letter, "position": position(pb)}
                    continue
                pos = position(pb)
                if pos not in visited:
                    visited.add(pos)
                    queue.append((save(pb), path + letter))
        report = {"rom_sha1": hashlib.sha1(ROM.read_bytes()).hexdigest(), "visited": len(visited),
                  "unvisited_queue": len(queue), "triggers": triggers}
        (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    main()
