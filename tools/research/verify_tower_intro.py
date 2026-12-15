"""Verify natural Witch Tower gate and expanded dungeon tutorial pages."""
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

GATE = ["CUTE AND PRETTY, SO VERY LOVELY!", "IT DID NOT OPEN.",
        "CUTE AND PRETTY, SO VERY LOVELY!", "THE DOOR OPENED."]
TUTORIAL = ["DUNGEONS ARE MAINLY", "TOWERS AND CAVES.", "USE UP STAIRS TO CLIMB TOWERS",
            "AND DOWN STAIRS TO DESCEND CAVES.", "ONCE YOU CHANGE FLOORS,", "YOU CANNOT GO BACK.",
            "HOWEVER, YOU CAN USE WINGED BOOTS", "OR AN ESCAPE SKILL", "TO LEAVE THE DUNGEON.",
            "NOW, A DIFFERENT SUBJECT...", "PRESS START TO SEE THE MAP.", "IT IS VERY USEFUL, BUT...",
            "ON THE FLOORS AHEAD,", "IT SHOWS ONLY WHERE YOU HAVE WALKED.", "UNVISITED AREAS ARE BLANK.",
            "DUNGEONS ARE FULL OF MYSTERIES!", "ALSO, THEIR MAPS CHANGE", "EACH TIME YOU ENTER."]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/tower_candidate.gbc")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    cases = []
    for name, state, pages in (("gate", "tower_entry.state", GATE),
                               ("tutorial", "tower_dungeon.state", TUTORIAL)):
        pb = nd.new_emulator(args.rom)
        events = []
        try:
            with (out / state).open("rb") as f:
                pb.load_state(f)
            nd.press(pb, "a", wait=12)
            baseline = None
            for index, text in enumerate(pages):
                for _ in range(3600):
                    pb.tick(1, False)
                    if pb.memory[0xFFD4] == 8:
                        break
                else:
                    raise RuntimeError(f"{name} page {index + 1} did not open")
                pb.tick(30, True)
                pb.memory[0xFF4F] = 0
                tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
                frame = border_cells(pb, False)
                f0 = bytes(pb.memory[0x8F00:0x8F10])
                if baseline is None:
                    baseline = (frame, f0)
                events.append({"expected": text, "bank": int(pb.memory[0xC706]),
                               "golden": tiles == b"".join(h.golden_tiles(text)[:31]),
                               "frame": all(v == baseline[0][i] for i, v in enumerate(frame) if i != 38)
                                        and f0 == baseline[1]})
                pb.screen.image.save(out / f"tower_expanded_{name}_{index + 1:02}.png")
                nd.press(pb, "a", wait=12)
            pb.tick(600, True)
            pb.screen.image.save(out / f"tower_expanded_{name}_end.png")
            with (out / f"tower_expanded_{name}_end.state").open("wb") as f:
                pb.save_state(f)
            cases.append({"case": name, "pages": events, "following_state": int(pb.memory[0xFFD4])})
        finally:
            pb.stop(save=False)
    failures = [{"case": case["case"], **event} for case in cases for event in case["pages"]
                if event["bank"] != 0x91 or not event["golden"] or not event["frame"]]
    report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(), "cases": cases, "failures": failures}
    (out / "tower_expanded_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"rom_sha1": report["rom_sha1"], "pages": sum(len(c["pages"]) for c in cases),
                      "failures": failures}, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
