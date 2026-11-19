"""Verify the first expanded Valhalla town interactions from natural checkpoints."""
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
    "tree": ("24_40C9_08_entry.state", ["A TREE.", "TREE, TREE, TREE!"]),
    "fountain": ("24_40DB_08_entry.state",
                 ["A FOUNTAIN.", "THE WATER IS CLEAR AND BEAUTIFUL."]),
    "history": ("24_4691_08_entry.state",
                ["THIS IS VALHALLA TOWN.", "THEY SAY A GREAT WAR",
                 "WAS FOUGHT HERE LONG AGO...", "BUT NOW LOOK AT IT.",
                 "IT HAS BECOME A FINE TOWN."]),
    "flowers": ("24_46D1_08_entry.state",
                ["THE FLOWERS ARE SO BEAUTIFUL!", "THEIR BEAUTY COULD ONLY",
                 "HAVE BEEN MADE BY NATURE.", "JUST LOOKING AT THEM",
                 "MAKES ME FEEL AT PEACE."]),
    "painter": ("24_4717_08_entry.state",
                ["WHEN I WAS YOUNG,", "I DREAMED OF BECOMING A PAINTER.",
                 "...BUT I NEVER DID.", "NOW I THINK I UNDERSTAND.",
                 "AS LONG AS YOU ONLY SAY", "YOU WANT TO BE A PAINTER,",
                 "YOU WILL NEVER BECOME ONE.", "WHEN YOU LOVE DRAWING SO MUCH",
                 "THAT YOU DRAW WITH ALL YOUR HEART,", "THAT IS WHEN YOU BECOME A PAINTER.",
                 "IT IS NOT ABOUT WANTING TO BE ONE.", "IT IS THE NEED TO DO SOMETHING",
                 "THAT EVENTUALLY BEARS FRUIT."]),
    "shop_child": ("24_48B2_08_entry.state",
                   ["THIS TOWN HAS PLENTY", "TO BE PROUD OF!", "ITS BEAUTIFUL STREETS",
                    "AND HISTORIC COSTUME SHOP!", "PLEASE VISIT ALBATROSS!", "HEH HEH...",
                    "THAT SHOP BELONGS TO MY FAMILY."]),
    "mother": ("24_4912_08_entry.state",
               ["I WILL BE A MOTHER SOON.", "IT FEELS STRANGE.", "SOMEONE LIKE ME",
                "IS GOING TO BE A PARENT.", "I CANNOT DO MUCH,",
                "AND I STILL FEEL LIKE A CHILD.", "A WOMAN BECOMES A MOTHER",
                "THE MOMENT SHE GIVES BIRTH...", "IT FRIGHTENS ME A LITTLE.",
                "WILL I BE ABLE TO BECOME", "A MOTHER IN THE TRUEST SENSE?"]),
    "pet_admirer": ("24_49A4_08_entry.state",
                    ["WHAT AN INTERESTING PET!", "I WISH I HAD ONE TOO!"]),
    "elizabeth_guide": ("24_4A21_08_entry.state",
                        ["AN OLD WOMAN NAMED ELIZABETH", "LIVES IN THIS HOUSE.",
                         "HER SWEETS ARE THE BEST!"]),
}


def wait_for_state(pb, state, limit=3600):
    for _ in range(limit):
        pb.tick(1, False)
        if pb.memory[0xFFD4] == state:
            return
    raise RuntimeError(f"state {state} was not reached")


def tile_bytes(pb):
    pb.memory[0xFF4F] = 0
    return bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path,
                        default=ROOT / "work/vwf/valhalla_town_candidate.gbc")
    args = parser.parse_args()
    checkpoints = ROOT / "work/vwf/valhalla_exploration/first_town"
    out = ROOT / "work/vwf/valhalla_town_check"
    out.mkdir(parents=True, exist_ok=True)
    reports = []
    for name, (state_name, pages) in CASES.items():
        pb = nd.new_emulator(args.rom)
        events = []
        try:
            with (checkpoints / state_name).open("rb") as state_file:
                pb.load_state(state_file)
            nd.press(pb, "a", wait=12)
            baseline = None
            for index, text in enumerate(pages):
                wait_for_state(pb, 8)
                pb.tick(30, True)
                frame = border_cells(pb, False)
                f0 = bytes(pb.memory[0x8F00:0x8F10])
                if baseline is None:
                    baseline = (frame, f0)
                events.append({
                    "expected": text,
                    "bank": int(pb.memory[0xC706]),
                    "golden": tile_bytes(pb) == b"".join(h.golden_tiles(text)[:31]),
                    "frame": all(value == baseline[0][cell]
                                 for cell, value in enumerate(frame) if cell != 38),
                    "f0": f0 == baseline[1],
                })
                pb.screen.image.save(out / f"{name}_{index + 1:02}.png")
                nd.press(pb, "a", wait=12)
            wait_for_state(pb, 0)
            pb.tick(60, True)
            pb.screen.image.save(out / f"{name}_end.png")
        finally:
            pb.stop(save=False)
        failures = [event for event in events
                    if event["bank"] != 0x91 or
                    not all(event[key] for key in ("golden", "frame", "f0"))]
        reports.append({"case": name, "pages": len(events), "failures": failures,
                        "following_state": 0})
    failures = [{"case": report["case"], "failure": failure}
                for report in reports for failure in report["failures"]]
    report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(),
              "cases": reports, "pages": sum(case["pages"] for case in reports),
              "failures": failures}
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
