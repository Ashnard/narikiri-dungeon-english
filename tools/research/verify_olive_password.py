"""Exercise the witch-tower question, choice, and password at high SCY."""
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
from qa_routes import held, tap

QUESTION = ["DO YOU KNOW THE WITCH TOWER?", "THEY SAY A VERY UNUSUAL GIRL", "LIVES THERE.",
            "WOULD YOU LIKE THE PASSWORD", "TO GET INSIDE?"]
ANSWER = ["CUTE AND PRETTY,", "AND EVER SO LOVELY!", "SAY IT LIKE A WITCH GIRL.",
          "...THAT IS WHAT THEY SAY.", "STRANGE, IS IT NOT?"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/olive_scroll_candidate.gbc")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    pb = nd.new_emulator(args.rom)
    events = []
    seen = set()
    try:
        def track(_):
            ptr = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
            if pb.memory[0xC706] == 0x21 and ptr in (0x4145, 0x418B, 0x41CB):
                seen.add(ptr)
        pb.hook_register(5, 0x4086, track, None)
        with (out / "olive_find_witch_b.state").open("rb") as f:
            pb.load_state(f)
        held(pb, "left", 32, 20)
        tap(pb, "up", 25)
        tap(pb, "a", 90)
        base_frame = None
        for section, pages in (("question", QUESTION), ("answer", ANSWER)):
            for index, text in enumerate(pages):
                wanted_state = 1 if section == "question" and index == len(pages) - 1 else 8
                for _ in range(3600):
                    if pb.memory[0xFFD4] == wanted_state:
                        break
                    pb.tick(1, False)
                else:
                    pb.tick(1, True)
                    pb.screen.image.save(out / "olive_password_timeout.png")
                    raise RuntimeError(f"{section} page {index + 1}: state {wanted_state} not reached; "
                                       f"actual {pb.memory[0xFFD4]}, source {pb.memory[0xC706]:02X}:"
                                       f"{pb.memory[0xC708]:02X}{pb.memory[0xC707]:02X}")
                pb.tick(30, True)
                pb.memory[0xFF4F] = 0
                tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
                origin_y, origin_x = int(pb.memory[0xC741]), int(pb.memory[0xC742])
                top = bytes(pb.memory[0x9800 + ((origin_y + 1) & 31) * 32 + ((origin_x + 2 + x) & 31)]
                            for x in range(16))
                frame = border_cells(pb, False)
                f0 = bytes(pb.memory[0x8F00:0x8F10])
                if base_frame is None:
                    base_frame = (frame, f0)
                event = {"section": section, "expected": text, "state": int(pb.memory[0xFFD4]),
                         "bank": int(pb.memory[0xC706]),
                         "golden": tiles == b"".join(h.golden_tiles(text)[:31]),
                         "map": top == bytes(range(0xE0, 0xF0)),
                         "frame": all(v == base_frame[0][i] for i, v in enumerate(frame) if i != 38)
                                  and f0 == base_frame[1]}
                events.append(event)
                pb.screen.image.save(out / f"olive_password_{section}_{index + 1:02}.png")
                nd.press(pb, "a", wait=12)
        # The stock acquisition notice is automatically closed by the event
        # script; it must still be reached after the translated answer.
        pb.tick(600, True)
        pb.screen.image.save(out / "olive_password_after.png")
        with (out / "olive_password_after.state").open("wb") as f:
            pb.save_state(f)
        failures = [event for event in events if not event["golden"] or not event["map"] or
                    not event["frame"] or event["bank"] != 0x91]
        report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(), "seen_entries": sorted(seen),
                  "pages": events, "failures": failures}
        (out / "olive_password_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({"rom_sha1": report["rom_sha1"], "seen_entries": report["seen_entries"],
                          "pages": len(events), "failures": failures}, indent=2))
        return int(bool(failures) or seen != {0x4145, 0x418B, 0x41CB})
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    raise SystemExit(main())
