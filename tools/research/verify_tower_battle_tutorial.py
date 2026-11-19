"""Verify the expanded Witch Tower battle-tutorial introduction."""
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

INTRO = [
    "OH! I ALMOST FORGOT.",
    "THE DOG STATUES IN THIS ROOM...",
    "DOGS OR ELEPHANTS, YOU ASK?",
    "UH... THEY ARE NOT ELEPHANTS.",
    "I MEAN STATUES OF DOGS.",
    "AHEM...",
    "ANYWAY, TALK TO THE DOGS",
    "AND CATS AROUND THE ROOM",
    "TO HEAR ABOUT BATTLES.",
    "WHY NOT SPEAK TO THEM NOW?",
    "HOW MYSTERIOUS...",
]

DIRECT_1 = [
    "THE LEADER CAN USE",
    "A SPECIAL COMMAND METHOD",
    "CALLED DIRECT INPUT.",
    "THE CHARACTER CONTROLLED THIS WAY",
    "HAS AN ARROW ABOVE THEIR HEAD.",
    "PRESS A ALONE",
    "TO PERFORM A NORMAL ATTACK.",
    "HOLD LEFT AND PRESS A",
    "TO DEFEND.",
    "HOLD UP, RIGHT, OR DOWN",
    "AND PRESS A",
    "TO USE THE ASSIGNED SKILL.",
    "IF NO SKILL IS ASSIGNED",
    "TO THAT DIRECTION,",
    "YOU WILL ATTACK NORMALLY.",
    "ASSIGN SKILLS",
    "ON THE SKILLS MENU.",
    "PRESS SELECT",
    "TO CHANGE TARGETS.",
    "YOU CANNOT USE ITEMS",
    "WITH DIRECT INPUT.",
    "TO USE AN ITEM, PRESS B",
    "TO OPEN THE BATTLE MENU,",
    "THEN CHOOSE ITEMS.",
    "CHOOSE FLEE THERE",
    "TO ESCAPE FROM BATTLE.",
]

DIRECT_2 = [
    "DID YOU HEAR ABOUT DIRECT INPUT 1",
    "FROM THE PIG?",
    "I WILL ASSUME YOU DID.",
    "WITH DIRECT INPUT,",
    "PRESS A WITH GOOD TIMING",
    "WHEN THE LEADER ATTACKS.",
    "THE DAMAGE MAY CHANGE.",
    "YOU MAY SCORE A CRITICAL HIT,",
    "OR ADD AN ELEMENT",
    "TO DEAL MORE DAMAGE.",
    "THIS IS A BENEFIT",
    "OF DIRECT INPUT.",
    "TRY PRESSING A",
    "AT DIFFERENT TIMES.",
]

ENCOUNTER_RANGE = [
    "WHEN YOU ENCOUNTER AN ENEMY,",
    "THE STARTING RANGE IS SET.",
    "THERE ARE THREE RANGES:",
    "CLOSE, MIDDLE, AND LONG.",
    "SOME COSTUMES ARE AFFECTED",
    "BY THE ENCOUNTER RANGE,",
    "WHICH CHANGES THEIR DAMAGE.",
    "FIGHTERS EXCEL AT CLOSE RANGE,",
    "WHILE HUNTERS EXCEL AT LONG RANGE.",
    "AND SO ON.",
]

BATTLE_MENU = [
    "CHARACTERS OTHER THAN THE LEADER",
    "ACT AUTOMATICALLY",
    "ACCORDING TO THEIR TACTICS.",
    "TO CHANGE TACTICS",
    "OR ISSUE A COMMAND,",
    "PRESS B TO OPEN THE BATTLE MENU",
    "AND CHOOSE IT THERE.",
    "TACTICS CHANGED IN BATTLE",
    "LAST ONLY FOR THAT BATTLE.",
    "TO KEEP THE SAME TACTICS,",
    "CHANGE THEM ON THE TACTICS SCREEN",
    "IN THE MAIN MENU.",
    "FORMATION AND LEADER",
    "CANNOT BE CHANGED DURING BATTLE.",
    "PLEASE REMEMBER THAT.",
]


def wait_for_state(pb, state, limit=3600):
    for _ in range(limit):
        pb.tick(1, False)
        if pb.memory[0xFFD4] == state:
            return
    raise RuntimeError(f"state {state} was not reached")


def move_to_statue(pb, which):
    upper = which in (1, 3)
    left = which in (1, 2)
    for _ in range(8 if upper else 6):
        nd.press(pb, "left" if left else "right", hold=18)
    if upper:
        for _ in range(3):
            nd.press(pb, "up", hold=18)
        nd.press(pb, "left" if left else "right", hold=18)
    nd.press(pb, "a", hold=18, wait=120)


def tile_bytes(pb):
    pb.memory[0xFF4F] = 0
    return bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])


def run_direct_case(rom, state_path, number, question, pages, out):
    pb = nd.new_emulator(rom)
    events = []
    try:
        with state_path.open("rb") as state_file:
            pb.load_state(state_file)
        move_to_statue(pb, number)
        if pb.memory[0xFFD4] != 1:
            raise RuntimeError(f"Direct Input {number} choice was not reached")
        question_ok = (int(pb.memory[0xC706]) == 0x91 and
                       tile_bytes(pb) == b"".join(h.golden_tiles(question)[:31]))
        nd.press(pb, "a", wait=12)
        baseline = None
        # Direct Input 1 deliberately has no final-page wait in the original.
        waiting_pages = pages if number != 1 else pages[:-1]
        for index, text in enumerate(waiting_pages):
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
                "frame": all(value == baseline[0][cell] for cell, value in enumerate(frame)
                         if cell != 38),
                "f0": f0 == baseline[1],
            })
            pb.screen.image.save(out / f"tower_direct_{number}_{index + 1:02}.png")
            nd.press(pb, "a", wait=12)
        if number == 1:
            wait_for_state(pb, 0)
            terminal = pages[-1]
            events.append({
                "expected": terminal,
                "bank": int(pb.memory[0xC706]),
                "golden": tile_bytes(pb) == b"".join(h.golden_tiles(terminal)[:31]),
                "frame": True,
                "f0": bytes(pb.memory[0x8F00:0x8F10]) == baseline[1],
            })
        else:
            wait_for_state(pb, 0)
        pb.tick(60, True)
        pb.screen.image.save(out / f"tower_direct_{number}_end.png")
    finally:
        pb.stop(save=False)
    failures = [event for event in events
                if event["bank"] != 0x91 or not all(event[key] for key in ("golden", "frame", "f0"))]
    return {"case": number, "question_ok": question_ok, "pages": len(events),
            "failures": failures, "following_state": 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path,
                        default=ROOT / "work/vwf/tower_battle_candidate.gbc")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    pb = nd.new_emulator(args.rom)
    events = []
    try:
        with (out / "tower_more_end.state").open("rb") as state_file:
            pb.load_state(state_file)
        nd.press(pb, "up", hold=25, wait=12)
        baseline = None
        for index, text in enumerate(INTRO):
            wait_for_state(pb, 8)
            pb.tick(30, True)
            pb.memory[0xFF4F] = 0
            tiles = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
            frame = border_cells(pb, False)
            f0 = bytes(pb.memory[0x8F00:0x8F10])
            if baseline is None:
                baseline = (frame, f0)
            event = {
                "expected": text,
                "bank": int(pb.memory[0xC706]),
                "golden": tiles == b"".join(h.golden_tiles(text)[:31]),
                "frame": all(value == baseline[0][cell] for cell, value in enumerate(frame)
                             if cell != 38),
                "f0": f0 == baseline[1],
            }
            events.append(event)
            pb.screen.image.save(out / f"tower_battle_intro_{index + 1:02}.png")
            nd.press(pb, "a", wait=12)
        wait_for_state(pb, 0)
        pb.tick(60, True)
        pb.screen.image.save(out / "tower_battle_intro_end.png")
        with (out / "tower_battle_intro_end.state").open("wb") as state_file:
            pb.save_state(state_file)
    finally:
        pb.stop(save=False)
    failures = [event for event in events
                if event["bank"] != 0x91 or not all(event[key] for key in ("golden", "frame", "f0"))]
    direct_cases = [
        run_direct_case(args.rom, out / "tower_battle_intro_end.state", 1,
                        "WOULD YOU LIKE AN EXPLANATION OF DIRECT INPUT 1?", DIRECT_1, out),
        run_direct_case(args.rom, out / "tower_battle_intro_end.state", 2,
                        "WOULD YOU LIKE AN EXPLANATION OF DIRECT INPUT 2?", DIRECT_2, out),
        run_direct_case(args.rom, out / "tower_battle_intro_end.state", 3,
                        "WOULD YOU LIKE AN EXPLANATION OF ENCOUNTER RANGE?",
                        ENCOUNTER_RANGE, out),
        run_direct_case(args.rom, out / "tower_battle_intro_end.state", 4,
                        "WOULD YOU LIKE AN EXPLANATION OF THE BATTLE MENU?",
                        BATTLE_MENU, out),
    ]
    failures.extend(
        failure
        for case in direct_cases
        for failure in ([{"case": case["case"], "reason": "question mismatch"}]
                        if not case["question_ok"] else []) + case["failures"]
    )
    report = {
        "rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(),
        "intro_pages": len(events),
        "direct_cases": direct_cases,
        "pages": len(events) + sum(case["pages"] for case in direct_cases),
        "failures": failures,
        "following_state": 0,
    }
    (out / "tower_battle_intro_check.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
