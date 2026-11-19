"""Check the expanded Norn scene from the natural house-exit checkpoint."""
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

PAGES = ["...DIOA...", "...MELA...", "I AM NORN...", "YOU WERE BORN UNDER A DARK FATE.",
         "IT IS THE DESTINY YOU BOTH BEAR.", "THE MISTAKES OF A PAST", "YOU HAVE NEVER KNOWN...",
         "AND THE SINS YOU MAY YET COMMIT...", "BUT THE FUTURE CAN BE CHANGED.",
         "WILL YOU PERISH WITH THAT DARK FATE,", "OR FORGE A DESTINY OF YOUR OWN?",
         "FIRST, YOU MUST MEET", "A WARRIOR OF TIME AND SPACE.", "SHE IS AT THE TOP OF THE TOWER.",
         "WHEN YOU REACH HER,", "I WILL APPEAR BEFORE YOU AGAIN", "AND TELL YOU THE REST.",
         "...SHE HAS VANISHED.", "FOR NOW, LET US GO OUTSIDE."]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/children_rooms_candidate.gbc")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    pb = nd.new_emulator(args.rom)
    events = []
    try:
        # Old-build checkpoint is already on the pre-Norn final page; none of
        # the new Norn streams has been read when this checkpoint was taken.
        with (out / "house_exploration/all_visited/27_4913_08.state").open("rb") as f:
            pb.load_state(f)
        nd.press(pb, "a", wait=12)
        baseline = None
        for index, text in enumerate(PAGES):
            for _ in range(3600):
                pb.tick(1, False)
                if pb.memory[0xFFD4] == 8:
                    break
            else:
                raise RuntimeError(f"Norn page {index + 1} did not open")
            pb.tick(30, True)
            pb.memory[0xFF4F] = 0
            tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
            frame = border_cells(pb, int(pb.memory[0xFF42]) >= 64)
            f0 = bytes(pb.memory[0x8F00:0x8F10])
            if baseline is None:
                baseline = (frame, f0)
            events.append({"expected": text, "bank": int(pb.memory[0xC706]),
                           "golden": tiles == b"".join(h.golden_tiles(text)[:31]),
                           "frame": all(v == baseline[0][i] for i, v in enumerate(frame) if i != 38)
                                    and f0 == baseline[1]})
            pb.screen.image.save(out / f"norn_expanded_{index + 1:02}.png")
            nd.press(pb, "a", wait=12)
        failed = [event for event in events if not event["golden"] or not event["frame"] or event["bank"] != 0x91]
        pb.tick(120, True)
        pb.screen.image.save(out / "norn_scene_end.png")
        with (out / "norn_scene_end.state").open("wb") as f:
            pb.save_state(f)
        result = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(), "pages": events,
                  "failures": failed, "final_state": int(pb.memory[0xFFD4])}
        (out / "norn_expanded_check.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps({"rom_sha1": result["rom_sha1"], "pages": len(events), "failures": failed}, indent=2))
        return int(bool(failed))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
