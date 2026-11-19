"""Map Valhalla and save natural A-button interaction checkpoints."""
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


def save(pb):
    stream = BytesIO()
    pb.save_state(stream)
    return stream.getvalue()


def position(pb):
    return ((int(pb.memory[0xFE01]) - 8 + int(pb.memory[0xFF43])) % 256,
            (int(pb.memory[0xFE00]) - 16 + int(pb.memory[0xFF42])) % 256)


def key(pb):
    # OAM tile/flags distinguish the four facing directions at one coordinate.
    return position(pb) + (int(pb.memory[0xFE02]), int(pb.memory[0xFE03]) & 0x60)


def press_unrendered(pb, button, hold=6, wait=18):
    pb.button_press(button)
    for _ in range(hold):
        pb.tick(1, False)
    pb.button_release(button)
    for _ in range(wait):
        pb.tick(1, False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "build/topnd_en_vwf.gbc")
    parser.add_argument("--state", type=Path, default=ROOT / "work/vwf/valhalla_entry.state")
    parser.add_argument("--tag", default="initial")
    parser.add_argument("--limit", type=int, default=1200)
    args = parser.parse_args()
    out = ROOT / "work/vwf/valhalla_exploration" / args.tag
    out.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(args.rom)
    triggers = {}
    transitions = {}
    try:
        with args.state.open("rb") as state_file:
            pb.load_state(state_file)
        if pb.memory[0xFFD4] == 8:
            press_unrendered(pb, "a", wait=30)
        if pb.memory[0xFFD4] != 0:
            raise RuntimeError(f"expected free movement, got state {pb.memory[0xFFD4]}")
        start = save(pb)
        queue = deque([(start, "")])
        visited = {key(pb)}
        while queue and len(visited) < args.limit:
            state, path = queue.popleft()

            # Probe the object/NPC in front of this facing state.
            pb.load_state(BytesIO(state))
            before = save(pb)
            press_unrendered(pb, "a")
            if pb.memory[0xFFD4] != 0:
                for _ in range(1200):
                    if pb.memory[0xFFD4] in (1, 8):
                        break
                    pb.tick(1, False)
                bank = int(pb.memory[0xC706])
                pointer = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
                label = f"{bank:02X}_{pointer:04X}_{int(pb.memory[0xFFD4]):02X}"
                if label not in triggers:
                    entry = out / f"{label}_entry.state"
                    entry.write_bytes(before)
                    pb.tick(1, True)
                    pb.screen.image.save(out / f"{label}.png")
                    triggers[label] = {"path": path, "position": position(pb),
                                       "entry_state": str(entry.relative_to(ROOT))}

            for button, letter in (("up", "U"), ("down", "D"),
                                   ("left", "L"), ("right", "R")):
                pb.load_state(BytesIO(state))
                pb.button_press(button)
                pb.tick(16, False)
                pb.button_release(button)
                pb.tick(16, False)
                state_value = int(pb.memory[0xFFD4])
                if state_value != 0:
                    for _ in range(1200):
                        if pb.memory[0xFFD4] in (1, 8):
                            break
                        pb.tick(1, False)
                    bank = int(pb.memory[0xC706])
                    pointer = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
                    label = f"{bank:02X}_{pointer:04X}_{int(pb.memory[0xFFD4]):02X}"
                    if label not in transitions:
                        pb.tick(1, True)
                        pb.screen.image.save(out / f"move_{label}.png")
                        transitions[label] = {"path": path + letter,
                                              "position": position(pb)}
                    continue
                next_key = key(pb)
                if next_key not in visited:
                    visited.add(next_key)
                    queue.append((save(pb), path + letter))
        report = {
            "rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(),
            "visited_facing_states": len(visited),
            "unvisited_queue": len(queue),
            "interactions": triggers,
            "movement_transitions": transitions,
        }
        (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    main()
