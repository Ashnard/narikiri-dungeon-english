"""Check both production redirect records at natural story checkpoints."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]
import nd
import vwf_rom_harness as h
from progress_vwf_saved_pages import border_cells

CASES = (
    ("martel", "rooms.state", False,
     ["A STATUE OF MARTEL.", "SHE IS THE SPIRIT OF", "THE WORLD TREE YGGDRASILL.",
      "DURING THE DHAOS WAR,", "SHE SAVED HIS SOUL", "AND HIS HOMEWORLD."],
     "WAIT... JUST NOW... DID YOU SEE SOMETHING?", 0x91),
    ("pet", "pet_prompt_entry.state", True,
     ["PETS CHANGE FORM AND SKILLS", "BASED ON THEIR NATURE AND FORM LEVEL.",
      "THEY HAVE THREE TRAITS:", "FRIENDSHIP, LOYALTY, AND WILDNESS.",
      "THEIR NATURE CHANGES WITH", "DIOA AND MELA."],
     "YOU CAN READ MANY GUIDES IN THIS HOUSE.", 0x91),
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/expanded_candidate.gbc")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    results = []
    for name, state, choose, expected_pages, following_text, following_bank in CASES:
        pb = nd.new_emulator(args.rom)
        try:
            with (out / "cold_story_english" / state).open("rb") as f:
                pb.load_state(f)
            if choose:
                pb.tick(600, True)
                if pb.memory[0xFFD4] != 1:
                    raise RuntimeError("pet choice did not open")
                nd.press(pb, "a", wait=120)
            else:
                nd.press(pb, "a", wait=120)  # upper-frame room label
            baseline = None
            pages = []
            for index, expected in enumerate(expected_pages):
                for _ in range(3600):
                    if pb.memory[0xFFD4] == 8:
                        break
                    pb.tick(1, False)
                else:
                    raise RuntimeError(f"{name}: page {index + 1} did not open")
                pb.tick(30, True)
                pb.memory[0xFF4F] = 0
                tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
                border = border_cells(pb, False)
                f0 = bytes(pb.memory[0x8F00:0x8F10])
                if baseline is None:
                    baseline = (border, f0)
                frame_ok = (all(v == baseline[0][i] for i, v in enumerate(border) if i != 38)
                            and f0 == baseline[1])
                page = {"text": expected, "source_bank": pb.memory[0xC706],
                        "golden_match": tiles == b"".join(h.golden_tiles(expected)[:31]),
                        "frame_ok": frame_ok}
                pages.append(page)
                pb.screen.image.save(out / f"expanded_candidate_{name}_{index + 1:02}.png")
                nd.press(pb, "a", wait=12)
            # The next page belongs to the game's original script, not bank 91.
            for _ in range(3600):
                if pb.memory[0xFFD4] == 8:
                    break
                pb.tick(1, False)
            pb.tick(30, True)
            pb.memory[0xFF4F] = 0
            following_tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
            result = {"case": name, "pages": pages, "following_state": pb.memory[0xFFD4],
                      "following_bank": pb.memory[0xC706],
                      "following_golden_match": following_tiles == b"".join(h.golden_tiles(following_text)[:31])}
            result["ok"] = (all(p["source_bank"] == 0x91 and p["golden_match"] and p["frame_ok"] for p in pages)
                            and result["following_state"] == 8 and result["following_bank"] == following_bank
                            and result["following_golden_match"])
            results.append(result)
        finally:
            pb.stop(save=False)
    report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(), "cases": results}
    (out / "expanded_candidate_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return int(not all(case["ok"] for case in results))


if __name__ == "__main__":
    raise SystemExit(main())
