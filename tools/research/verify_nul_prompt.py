"""Verify a natural NUL-ended question survives opening the yes/no widget."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]
sys.path.insert(0, str(ROOT / "script"))
import nd
import vwf_rom_harness as harness
from vwf_expanded_text import ENTRIES


def main():
    rom = ROOT / "build" / "topnd_en_vwf.gbc"
    out = ROOT / "work" / "vwf"
    pb = nd.new_emulator(rom)
    try:
        with (out / "cold_story_english" / "pet_prompt_entry.state").open("rb") as stream:
            pb.load_state(stream)
        for _ in range(600):
            pb.tick(1, False)
        pb.tick(1, True)
        pb.memory[0xFF4F] = 0
        actual = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
        expected = b"".join(harness.golden_tiles(ENTRIES[0x09C1FE])[:31])
        image = out / "nul_pet_prompt.png"
        pb.screen.image.save(image)
        report = {"rom_sha1": hashlib.sha1(rom.read_bytes()).hexdigest(),
                  "state": pb.memory[0xFFD4], "tiles_match_golden": actual == expected,
                  "actual_sha1": hashlib.sha1(actual).hexdigest(),
                  "expected_sha1": hashlib.sha1(expected).hexdigest(), "image": str(image)}
        # This checkpoint has SCX=96, SCY=0. Check the displayed map, not
        # just the graphics: the old regression left correct tiles invisible.
        report["question_map_ok"] = (
            bytes(pb.memory[0x99CE:0x99DE]) == bytes(range(0xE0, 0xF0))
            and bytes(pb.memory[0x9A0E:0x9A1D]) == bytes(range(0xF1, 0x100))
        )
        report["frame_ok"] = (
            bytes(pb.memory[0x99AC:0x99C0]) == bytes([5] + [15] * 18 + [6])
            and bytes(pb.memory[0x9A2C:0x9A40]) == bytes([7] + [15] * 18 + [8])
            and all(pb.memory[a] == 14 for a in (0x99CC, 0x99DF, 0x99EC, 0x99FF, 0x9A0C, 0x9A1F))
        )
        report["choice_open_without_extra_input"] = report["state"] == 1
        nd.press(pb, "a", wait=120)
        report["after_answer_state"] = pb.memory[0xFFD4]
        report["after_answer_pc"] = f"{pb.register_file.PC:04X}"
        pb.screen.image.save(out / "nul_pet_prompt_after_answer.png")
        (out / "nul_pet_prompt.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return int(not all(report[key] for key in ("tiles_match_golden", "question_map_ok",
                                                   "frame_ok", "choice_open_without_extra_input")))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
