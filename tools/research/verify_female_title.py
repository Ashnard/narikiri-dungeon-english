"""Follow the alternate player-gender path to its expanded title option."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/research")]
import nd
import vwf_rom_harness as h
from progress_vwf_name import name_keyboard_open


def main():
    rom = ROOT / "work/vwf/naming_candidate.gbc"
    out = ROOT / "work/vwf"
    pb = nd.new_emulator(rom)
    found_entry = False
    try:
        def track(_):
            nonlocal found_entry
            ptr = pb.memory[0xC707] | pb.memory[0xC708] << 8
            if pb.memory[0xC706] == 0x27 and ptr == 0x45F9:
                found_entry = True
        pb.hook_register(5, 0x4086, track, None)
        # This is the natural choice checkpoint from the immediately preceding
        # build, before any of the newly expanded naming strings are read.
        with (out / "cold_story_house_final/final.state").open("rb") as stream:
            pb.load_state(stream)
        nd.press(pb, "right", wait=30)
        nd.press(pb, "a", wait=120)
        keyboard_frames = 0
        previous = None
        text_seen = False
        for frame in range(9000):
            pb.tick(1, True)
            state = int(pb.memory[0xFFD4])
            if state in (0, 1) and frame % 3 == 0:
                keyboard_frames = keyboard_frames + 3 if name_keyboard_open(pb, states=(0, 1)) else 0
            elif state not in (0, 1):
                keyboard_frames = 0
            if keyboard_frames >= 30:
                for button in (("a", "a") if state == 0 else ("right", "down", "a", "a", "a")):
                    nd.press(pb, button, wait=12)
                pb.tick(120, False)
                nd.press(pb, "down", wait=12)
                nd.press(pb, "a", wait=120)
                keyboard_frames = 0
            pointer = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
            key = (state, int(pb.memory[0xC706]), pointer)
            if state == 8 and key != previous:
                pb.tick(30, True)
                if found_entry:
                    pb.memory[0xFF4F] = 0
                    tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
                    text_seen = tiles == b"".join(h.golden_tiles("3: GIVE ME A SPECIAL TITLE.")[:31])
                    pb.screen.image.save(out / "female_title_option.png")
                    if text_seen:
                        break
                nd.press(pb, "a", wait=12)
                previous = key
            elif state != 8:
                previous = None
        result = {"rom_sha1": hashlib.sha1(rom.read_bytes()).hexdigest(),
                  "female_entry_seen": found_entry, "tiles_match_golden": text_seen, "frames": frame}
        (out / "female_title_option.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2))
        return int(not (found_entry and text_seen))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
