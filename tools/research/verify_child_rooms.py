"""Replay natural child-room and exit triggers against the expanded ROM."""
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

CASES = {
    "girl": ("cold_story_naming_final/final.state", "DDDRRRRU", 0x4556,
             ["THIS IS THE ROOM OF MELA.", "WHAT A CUTE ROOM!"]),
    "boy": ("cold_story_naming_final/final.state", "DDDLLLLLLLLLLLU", 0x457C,
            ["THIS IS THE ROOM OF DIOA.", "LOOK AT ALL THE THINGS HERE!"]),
    "wardrobe": ("cold_story_naming_final/final.state", "DDDRRRRU", 0x4818,
                 ["THIS IS A COSTUME CASE.", "IT STORES YOUR OUTFITS.",
                  "STAND IN FRONT OF IT", "AND PRESS THE A BUTTON.", "GO AHEAD AND TRY IT!"]),
    "costume_reminder": ("27_4596_08_walk_end.state", "EXIT", 0x4864,
                         ["IF I MAY OFFER SOME ADVICE...", "WITHOUT A COSTUME,",
                          "THE TWINS CANNOT USE THEIR FULL POWER.", "A NARIKIRI IS WEAK",
                          "AND CANNOT BUILD CP.", "IN OTHER WORDS,", "THERE IS NO BENEFIT.",
                          "PLEASE DRESS DIOA AND MELA", "IN COSTUMES."]),
    "exit": ("cold_story_naming_final/final.state", "DDDDLLLDDLLDDRD", 0x48E3,
             ["HAVE YOU LOOKED AROUND", "ALL OF MY HOME YET?"]),
    "exit_ready": ("natural_all_visited.state", "DDDDDDD", 0x48FB,
                   ["ALL RIGHT, LET US GO.", "WHERE SHOULD WE GO FIRST?"]),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/children_rooms_candidate.gbc")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    results = []
    for name, (state, path, target, pages) in CASES.items():
        pb = nd.new_emulator(args.rom)
        reached = False
        events = []
        try:
            def track(_):
                nonlocal reached
                ptr = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
                if pb.memory[0xC706] == 0x27 and ptr == target:
                    reached = True
            pb.hook_register(5, 0x4086, track, None)
            with (out / state).open("rb") as stream:
                pb.load_state(stream)
            if path == "EXIT":
                pb.button_press("right")
                pb.tick(85, False)
                pb.button_release("right")
                pb.tick(30, False)
            else:
                keys = {"U": "up", "D": "down", "L": "left", "R": "right"}
                for letter in path:
                    pb.button_press(keys[letter])
                    pb.tick(16, False)
                    pb.button_release(keys[letter])
                    pb.tick(16, False)
            # When the case is triggered after the room introduction, advance
            # preceding pages until the target source entry is dispatched.
            for _ in range(8000):
                if reached:
                    break
                if pb.memory[0xFFD4] == 8:
                    nd.press(pb, "a", wait=35)
                else:
                    pb.tick(1, False)
            if not reached:
                raise RuntimeError(f"{name}: source entry {target:04X} not reached")
            baseline = None
            for index, text in enumerate(pages):
                for _ in range(3600):
                    pb.tick(1, False)
                    if pb.memory[0xFFD4] == 8:
                        break
                else:
                    raise RuntimeError(f"{name}: page {index + 1} did not open")
                pb.tick(30, True)
                pb.memory[0xFF4F] = 0
                actual = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
                frame = border_cells(pb, int(pb.memory[0xFF42]) >= 64)
                f0 = bytes(pb.memory[0x8F00:0x8F10])
                if baseline is None:
                    baseline = (frame, f0)
                event = {"expected": text, "bank": int(pb.memory[0xC706]),
                         "golden": actual == b"".join(h.golden_tiles(text)[:31]),
                         "frame": all(v == baseline[0][i] for i, v in enumerate(frame) if i != 38)
                                  and f0 == baseline[1]}
                events.append(event)
                pb.screen.image.save(out / f"child_rooms_{name}_{index + 1:02}.png")
                if index + 1 < len(pages):
                    nd.press(pb, "a", wait=12)
            results.append({"case": name, "pages": events})
        finally:
            pb.stop(save=False)
    failures = [{"case": case["case"], **page} for case in results for page in case["pages"]
                if not page["golden"] or not page["frame"] or page["bank"] != 0x91]
    report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(), "cases": results,
              "failures": failures}
    (out / "child_rooms_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"rom_sha1": report["rom_sha1"],
                      "pages": sum(len(case["pages"]) for case in results), "failures": failures}, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
