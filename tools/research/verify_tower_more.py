"""Check the dungeon tutorial choice and optional expanded explanation."""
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

PAGES = ["ABOUT TRAPS:", "DUNGEONS CONTAIN MANY TRAPS.", "SOME FLOORS HURT WHEN YOU WALK,",
         "AND PITFALLS DROP YOU", "TO THE FLOOR BELOW.", "ABOUT CLEARING DUNGEONS:",
         "A BOSS WAITS ON THE FINAL FLOOR.", "DEFEAT IT TO CLEAR THE DUNGEON.",
         "YOU CAN RETURN EVEN AFTER CLEARING IT.", "HOW TO RECOGNIZE A CLEARED DUNGEON:",
         "ON THE WORLD MAP, SELECT ITS NAME.", "A STAR BY ITS NAME MEANS", "YOU HAVE CLEARED IT."]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/tower_candidate.gbc")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    pb = nd.new_emulator(args.rom)
    events = []
    try:
        with (out / "tower_expanded_tutorial_end.state").open("rb") as f:
            pb.load_state(f)
        if pb.memory[0xFFD4] != 1:
            raise RuntimeError("tutorial yes/no choice was not reached")
        pb.memory[0xFF4F] = 0
        question_tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
        question_ok = question_tiles == b"".join(h.golden_tiles("WOULD YOU LIKE TO HEAR MORE ABOUT DUNGEONS?")[:31])
        nd.press(pb, "a", wait=12)
        baseline = None
        for index, text in enumerate(PAGES):
            for _ in range(3600):
                pb.tick(1, False)
                if pb.memory[0xFFD4] == 8:
                    break
            else:
                raise RuntimeError(f"optional tutorial page {index + 1} did not open")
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
            pb.screen.image.save(out / f"tower_more_{index + 1:02}.png")
            nd.press(pb, "a", wait=12)
        pb.tick(600, True)
        pb.screen.image.save(out / "tower_more_end.png")
        with (out / "tower_more_end.state").open("wb") as f:
            pb.save_state(f)
        failures = [e for e in events if e["bank"] != 0x91 or not e["golden"] or not e["frame"]]
        report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(), "question_ok": question_ok,
                  "pages": events, "failures": failures, "following_state": int(pb.memory[0xFFD4])}
        (out / "tower_more_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({"rom_sha1": report["rom_sha1"], "question_ok": question_ok,
                          "pages": len(events), "failures": failures,
                          "following_state": report["following_state"]}, indent=2))
        return int(bool(failures) or not question_ok)
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
