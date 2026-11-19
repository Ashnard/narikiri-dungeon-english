"""Verify the expanded Olive villager dialogue through a natural interaction."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/research")]
import nd
import vwf_rom_harness as h
from progress_vwf_saved_pages import border_cells
from qa_routes import held

PAGES = ["WELCOME TO OLIVE VILLAGE!", "IT IS AN OASIS IN THE DESERT,", "BUT IT IS VERY HOT HERE."]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/children_rooms_candidate.gbc")
    parser.add_argument("--tree", action="store_true", help="check the natural tree interaction")
    args = parser.parse_args()
    pb = nd.new_emulator(args.rom)
    out = ROOT / "work/vwf"
    reached = False
    events = []
    pages = ["A TREE.", "TREE, TREE, TREE!"] if args.tree else PAGES
    target = 0x4071 if args.tree else 0x411E
    suffix = "_tree" if args.tree else ""
    try:
        def track(_):
            nonlocal reached
            ptr = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
            if pb.memory[0xC706] == 0x21 and ptr == target:
                reached = True
        pb.hook_register(5, 0x4086, track, None)
        state = "natural_olive_talk_walk_end.state" if args.tree else "natural_olive_green.state"
        with (out / state).open("rb") as f:
            pb.load_state(f)
        if args.tree:
            for key, frames in (("left", 32), ("up", 180), ("right", 48)):
                held(pb, key, frames, 40)
        else:
            nd.press(pb, "left", wait=25)
        nd.press(pb, "a", wait=40)
        if not reached:
            raise RuntimeError("natural Olive villager entry was not dispatched")
        baseline = None
        for index, text in enumerate(pages):
            for _ in range(3600):
                pb.tick(1, False)
                if pb.memory[0xFFD4] == 8:
                    break
            else:
                raise RuntimeError(f"Olive villager page {index + 1} did not open")
            pb.tick(30, True)
            pb.memory[0xFF4F] = 0
            actual = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
            frame = border_cells(pb, int(pb.memory[0xFF42]) >= 64)
            f0 = bytes(pb.memory[0x8F00:0x8F10])
            if baseline is None:
                baseline = (frame, f0)
            events.append({"expected": text, "bank": int(pb.memory[0xC706]),
                           "golden": actual == b"".join(h.golden_tiles(text)[:31]),
                           "frame": all(v == baseline[0][i] for i, v in enumerate(frame) if i != 38)
                                    and f0 == baseline[1]})
            pb.screen.image.save(out / f"olive_npc_expanded{suffix}_{index + 1:02}.png")
            nd.press(pb, "a", wait=12)
        failures = [event for event in events if not event["golden"] or not event["frame"] or event["bank"] != 0x91]
        report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(), "pages": events,
                  "failures": failures}
        (out / f"olive_npc_expanded{suffix}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return int(bool(failures))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
