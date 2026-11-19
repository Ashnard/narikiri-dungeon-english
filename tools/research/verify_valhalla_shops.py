"""Verify the expanded Valhalla shop and house interactions from natural checkpoints."""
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
    "albatross_clerk": ("albatross_shop/24_40F5_08_entry.state",
                        ["WE HAVE ALL KINDS OF", "COSTUMES READY FOR YOU."]),
    "albatross_sign": ("albatross_shop/24_4D67_08_entry.state",
                       ["MAKING CLOTHES FOR", "400 YEARS! WE ARE",
                        "EVERYONES ALBATROSS!"]),
    "albatross_plant": ("albatross_shop/24_4179_08_entry.state",
                        ["EVER GREEN", "PLEASE TAKE GOOD CARE", "OF THE PLANTS."]),
    "eagle_clerk": ("eagle_shop/24_4109_08_entry.state", ["WELCOME."]),
    "eagle_box": ("eagle_shop/24_4196_08_entry.state",
                  ["AAH, DONT PEEK! NO!", "...BUT A BOX CANNOT", "TALK, OF COURSE."]),
    "eagle_plant": ("eagle_shop/24_4179_08_entry.state",
                    ["EVER GREEN", "PLEASE TAKE GOOD CARE", "OF THE PLANTS."]),
    "eliza_drawer": ("elizabeth_house/24_4168_08_entry.state",
                     ["IT IS NOT NICE TO OPEN", "ANOTHER PERSONS DRAWER",
                      "WITHOUT PERMISSION."]),
    "eliza_grandma": ("elizabeth_house/24_4AB7_08_entry.state",
                      ["MY GRANDCHILDS BIRTHDAY", "IS COMING SOON...",
                       "BUT MY LEGS ARE BAD...",
                       "AND I AM AFRAID OF HEIGHTS,", "SO I CANNOT FLY.",
                       "THAT IS WHY I CANNOT", "GO TO MY GRANDCHILD.",
                       "AT LEAST I WANT TO", "DELIVER A BIRTHDAY GIFT...",
                       "WOULD YOU DELIVER IT", "IN MY PLACE?"]),
    # The request's state-1 choice accepts and continues into the expanded
    # follow-up. The last page, "TOOK DELIVERY.", is still a native bank-36
    # string; the four before it are expanded and live in bank 0x91.
    "eliza_quest_yes": {
        "state": "elizabeth_house/24_4AB7_08_entry.state",
        "pages": ["MY GRANDCHILDS BIRTHDAY", "IS COMING SOON...",
                  "BUT MY LEGS ARE BAD...",
                  "AND I AM AFRAID OF HEIGHTS,", "SO I CANNOT FLY.",
                  "THAT IS WHY I CANNOT", "GO TO MY GRANDCHILD.",
                  "AT LEAST I WANT TO", "DELIVER A BIRTHDAY GIFT...",
                  "WOULD YOU DELIVER IT", "IN MY PLACE?",
                  "THANK YOU.", "MY GRANDCHILD LIVES", "IN OLIVE VILLAGE.",
                  "HER NAME IS ARISA...", "TOOK DELIVERY."],
        "choice_after": 11,
        "banks": {15: 0x24},
    },
}

# Cases that deliberately keep their short original-slot translation.
BANKS = {"eagle_clerk": 0x24}


def wait_for_state(pb, state, limit=3600):
    for _ in range(limit):
        pb.tick(1, False)
        if pb.memory[0xFFD4] == state:
            return
    raise RuntimeError(f"state {state} was not reached")


def wait_for_any(pb, states, limit=3600):
    for _ in range(limit):
        pb.tick(1, False)
        value = int(pb.memory[0xFFD4])
        if value in states:
            return value
    raise RuntimeError(f"none of states {states} was reached")


def tile_bytes(pb):
    pb.memory[0xFF4F] = 0
    return bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "build/topnd_en_vwf.gbc")
    args = parser.parse_args()
    checkpoints = ROOT / "work/vwf/valhalla_exploration"
    out = ROOT / "work/vwf/valhalla_shops_check"
    out.mkdir(parents=True, exist_ok=True)
    reports = []
    for name, case in CASES.items():
        if isinstance(case, tuple):
            state_name, pages = case
            choice_after, bank_overrides = None, {}
        else:
            state_name, pages = case["state"], case["pages"]
            choice_after = case.get("choice_after")
            bank_overrides = case.get("banks", {})
        pb = nd.new_emulator(args.rom)
        events = []
        try:
            with (checkpoints / state_name).open("rb") as state_file:
                pb.load_state(state_file)
            nd.press(pb, "a", wait=12)
            baseline = None
            for index, text in enumerate(pages):
                if choice_after is not None and index == choice_after:
                    wait_for_state(pb, 1)
                    pb.tick(30, True)
                    pb.screen.image.save(out / f"{name}_choice.png")
                    nd.press(pb, "a", wait=12)
                wait_for_state(pb, 8)
                pb.tick(30, True)
                frame = border_cells(pb, False)
                f0 = bytes(pb.memory[0x8F00:0x8F10])
                if baseline is None:
                    baseline = (frame, f0)
                events.append({
                    "index": index,
                    "expected": text,
                    "bank": int(pb.memory[0xC706]),
                    "golden": tile_bytes(pb) == b"".join(h.golden_tiles(text)[:31]),
                    "frame": all(value == baseline[0][cell]
                                 for cell, value in enumerate(frame) if cell != 38),
                    "f0": f0 == baseline[1],
                })
                pb.screen.image.save(out / f"{name}_{index + 1:02}.png")
                nd.press(pb, "a", wait=12)
            following_state = wait_for_any(pb, (0, 1, 8))
            pb.tick(60, True)
            pb.screen.image.save(out / f"{name}_end.png")
        finally:
            pb.stop(save=False)
        failures = [event for event in events
                    if event["bank"] != bank_overrides.get(event["index"], BANKS.get(name, 0x91)) or
                    not all(event[key] for key in ("golden", "frame", "f0"))]
        reports.append({"case": name, "pages": len(events), "failures": failures,
                        "following_state": following_state})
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
