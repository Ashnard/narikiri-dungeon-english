"""Cold-boot either ROM and advance dialogue/default names without savestates."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]
import nd
import vwf_rom_harness as harness
from progress_vwf_name import name_keyboard_open


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--japanese", action="store_true")
    parser.add_argument("--resume", action="store_true", help="continue this ROM's latest generated checkpoint")
    parser.add_argument("--answer-choice", action="store_true", help="accept the selected choice at a resumed boundary")
    parser.add_argument("--rom", type=Path, help="use a specific English ROM")
    parser.add_argument("--tag", help="separate output directory suffix for this run")
    args = parser.parse_args()
    rom = (ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc" if args.japanese
           else ROOT / "build" / "topnd_en_vwf.gbc")
    if args.rom:
        if args.japanese:
            parser.error("--rom and --japanese cannot be combined")
        rom = args.rom if args.rom.is_absolute() else ROOT / args.rom
    tag = args.tag or ("japanese" if args.japanese else "english")
    if not tag.replace("_", "").isalnum():
        parser.error("--tag must contain only letters, digits and underscores")
    out = ROOT / "work" / "vwf" / f"cold_story_{tag}"
    out.mkdir(exist_ok=True)
    pb = nd.new_emulator(rom)
    events = []
    prior = None
    glyphs = []
    if not args.japanese:
        checkpoints = {0x417C: "story_intro", 0x41FE: "pet_prompt", 0x42A3: "house_books",
                       0x42DF: "house_book_example", 0x4307: "house_rooms", 0x4367: "house_save",
                       0x4415: "forgotten_question", 0x4451: "ask_name", 0x446B: "ask_title",
                       0x449D: "change_title", 0x44BB: "frog_figurine", 0x44DD: "dash_map",
                       0x45A4: "address_options", 0x45DE: "grand_title", 0x45F9: "lovely_title"}
        saved_checkpoints = set()
        def prompt_entry(_):
            pointer = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
            if pointer in checkpoints and pointer not in saved_checkpoints and pb.memory[0xC706] == 39:
                with (out / f"{checkpoints[pointer]}_entry.state").open("wb") as stream:
                    pb.save_state(stream)
                saved_checkpoints.add(pointer)
        pb.hook_register(5, 0x4086, prompt_entry, None)
        def glyph_hook(_):
            old_bank = pb.memory[0xFF70] & 7
            pb.memory[0xFF70] = harness.VWF_WRAM_BANK
            active = pb.memory[harness.PAGE_ACTIVE]
            pb.memory[0xFF70] = old_bank or 1
            glyphs.append((int(pb.register_file.B), active == 0x5A))
        pb.hook_register(5, 0x40BB, glyph_hook, None)
    try:
        if args.resume:
            prior = json.loads((out / "report.json").read_text(encoding="utf-8"))
            if prior["rom_sha1"] != hashlib.sha1(rom.read_bytes()).hexdigest():
                raise RuntimeError("checkpoint belongs to a different ROM build")
            with (out / "final.state").open("rb") as stream:
                pb.load_state(stream)
            events = prior["events"][:]
            if args.answer_choice:
                nd.press(pb, "a", wait=120)
        else:
            if args.answer_choice:
                parser.error("--answer-choice requires --resume")
            pb.tick(3200, True)
            nd.press(pb, "start", wait=90)
            nd.press(pb, "up", wait=60)
            nd.press(pb, "a", wait=30)
        previous = None
        keyboard_frames = 0
        idle = 0
        keys_held = 0
        keyboard_attempts = 0
        stop_reason = "frame_limit"
        activity_key = None
        for frame in range(18000):
            pb.tick(1, True)
            state = int(pb.memory[0xFFD4])
            bank = int(pb.memory[0xC706])
            pointer = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
            key = (state, bank, pointer)
            if key != activity_key:
                idle = 0
                activity_key = key
            if state in (0, 1) and frame % 3 == 0:
                keyboard_frames = keyboard_frames + 3 if name_keyboard_open(pb, states=(0, 1)) else 0
            elif state not in (0, 1):
                keyboard_frames = 0
            if keyboard_frames >= 30:
                keyboard_attempts += 1
                if keyboard_attempts > 4:
                    stop_reason = "keyboard_confirmation_failed"
                    break
                path = out / f"keyboard_{len(events):02}.png"
                pb.screen.image.save(path)
                events.append({"kind": "keyboard", "frame": frame, "image": str(path)})
                # Use the tested input/confirmation sequence from the cold
                # name route, rather than repeatedly pressing an inactive DONE.
                for button in (("a", "a") if state == 0 else ("right", "down", "a", "a", "a")):
                    nd.press(pb, button, wait=12)
                pb.tick(120, True)
                nd.press(pb, "down", wait=12)
                nd.press(pb, "a", wait=120)
                keyboard_frames = 0
                idle = 0
                continue
            if state == 8 and key != previous:
                pb.tick(30, True)  # drain the final page upload before input
                path = out / f"page_{len(events):02}.png"
                pb.screen.image.save(path)
                events.append({"kind": "page", "frame": frame, "source": f"{bank:02X}:{pointer:04X}",
                               "image": str(path), "glyphs": len(glyphs),
                               "native_glyphs": sum(not active for _code, active in glyphs),
                               "rendered_text": "".join(harness.glyph_for_encoded_code().get(code, "?")
                                                        for code, _active in glyphs)})
                glyphs.clear()
                pb.button_press("a")
                keys_held = 6
                previous = key
                idle = 0
            elif state != 8:
                previous = None
            if keys_held:
                keys_held -= 1
                if not keys_held:
                    pb.button_release("a")
            idle += 1
            if idle >= 1800:
                stop_reason = "idle_boundary"
                break
        pb.screen.image.save(out / "final.png")
        with (out / "final.state").open("wb") as stream:
            pb.save_state(stream)
        with (out / f"boundary_{bank:02X}_{pointer:04X}.state").open("wb") as stream:
            pb.save_state(stream)
        report = {"rom_sha1": hashlib.sha1(rom.read_bytes()).hexdigest(), "events": events,
                  "frames": frame, "final_state": state, "final_source": f"{bank:02X}:{pointer:04X}",
                  "stop_reason": stop_reason, "keyboard_attempts": keyboard_attempts,
                  "resumed": args.resume, "prior_frames": (prior or {}).get("frames", 0),
                  "pc": f"{pb.register_file.PC:04X}", "sp": f"{pb.register_file.SP:04X}"}
        report["prologue_end_reached"] = any(
            event.get("source", "").startswith("28:") and
            0x5DE0 <= int(event["source"].split(":")[1], 16) < 0x5DE6 for event in events)
        (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({key: value for key, value in report.items() if key != "events"}, indent=2))
        print(f"{len(events)} dialogue/keyboard events")
    finally:
        pb.stop(save=False)
    return int(stop_reason != "idle_boundary" or not report["prologue_end_reached"])


if __name__ == "__main__":
    raise SystemExit(main())
