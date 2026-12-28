"""qa_routes.py: scripted, headless screen routes for the current build.

The routes are the project's stand-in for manual play-testing: each one boots the build (optionally with a
battery save or a PyBoy state), drives a fixed input sequence, and writes one PNG per checkpoint plus a
manifest. No user needs to play to the scene.

    python -X utf8 tools/qa_routes.py --list
    python -X utf8 tools/qa_routes.py --route battle_item
    python -X utf8 tools/qa_routes.py --all

Run it with the project runtime (it needs PyBoy from work/pylibs):

    $RUNTIME_PY -X utf8 tools/qa_routes.py --route battle_item

Output: work/qa/routes/<route>/fNNN.png and manifest.txt.
"""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "research"))
import nd  # noqa: E402

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
JP_SAVE = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).sav"
VWF_COSTUME_SAVE = ROOT.parent / "tests" / "costume-menu-bug" / "test_save.sav"
OUT = ROOT / "work" / "qa" / "routes"


def advance(pb, frames, render_last=True):
    """Advance exact emulated frames without rendering every intermediate frame."""
    if frames <= 0:
        return
    if render_last:
        if frames > 1:
            pb.tick(frames - 1, False)
        pb.tick(1, True)
    else:
        pb.tick(frames, False)


def tap(pb, key, settle=30):
    pb.button_press(key.upper())
    advance(pb, 6, render_last=False)
    pb.button_release(key.upper())
    advance(pb, settle)


def held(pb, key, frames, settle=18):
    pb.button_press(key.upper())
    advance(pb, frames, render_last=False)
    pb.button_release(key.upper())
    advance(pb, settle)


# Steps: ("tap", KEY, settle), ("hold", KEY, frames, settle), ("repeat", KEY, count, settle),
# ("shot", NAME), ("wait", frames).
# The battle route follows docs/re/emulation.md and work/battle_item_en.py.
ROUTES = {
    "village_tutorial_map": {
        "state": ROOT / "work" / "vwf" / "village_verified_continue_walk_end.state",
        "steps": [
            ("shot", "tutorial_finished"),
            ("tap", "start", 60), ("shot", "local_map"),
            ("tap", "b", 60), ("shot", "map_return"),
            ("tap", "b", 60), ("shot", "pause_after_tutorial"),
        ],
    },
    "state_room": {
        "state": ROOT / "work" / "states" / "gameplay_en.state",
        "steps": [("wait", 30), ("shot", "room")],
    },
    "state_pause": {
        "state": ROOT / "work" / "states" / "pausemenu.state",
        "steps": [("wait", 30), ("shot", "pause")],
    },
    "vwf_costume_info_return": {
        "save": VWF_COSTUME_SAVE,
        "boot_frames": 600,
        "steps": [
            ("tap", "a", 60), ("tap", "start", 60),
            ("tap", "a", 60), ("tap", "a", 120), ("tap", "a", 60),
            ("shot", "save_loaded"),
            ("repeat", "up", 4, 28), ("repeat", "left", 5, 28),
            ("shot", "positioned"),
            ("tap", "b", 100), ("tap", "b", 100),
            ("repeat", "up", 5, 28), ("tap", "a", 60),
            ("shot", "costume_list"),
            ("repeat", "right", 2, 28), ("tap", "a", 60), ("tap", "a", 60),
            ("wait", 120), ("shot", "costume_info"),
            ("tap", "b", 60), ("shot", "costume_list_return"),
        ],
    },
    "pause_menu": {
        "save": JP_SAVE,
        "steps": [
            ("tap", "start", 90), ("tap", "a", 90), ("tap", "a", 180), ("tap", "a", 60),
            ("shot", "room"),
            ("tap", "b", 90),
            ("shot", "pause"),
        ],
    },
    # The cursor arrow must be there on the status page and in the menu after it (D67). It blinks, hence two shots.
    "status_return": {
        "save": JP_SAVE,
        "steps": [
            ("tap", "start", 90), ("tap", "a", 90), ("tap", "a", 180), ("tap", "a", 60),
            ("tap", "b", 90), ("repeat", "down", 5, 20), ("tap", "a", 90), ("tap", "a", 110),
            ("shot", "status"), ("wait", 16), ("shot", "status_b"),
            ("tap", "b", 90),
            ("shot", "menu_return"), ("wait", 16), ("shot", "menu_return_b"),
        ],
    },
    "items_menu": {
        "save": JP_SAVE,
        "steps": [
            ("tap", "start", 90), ("tap", "a", 90), ("tap", "a", 180), ("tap", "a", 60),
            ("tap", "b", 90),
            ("tap", "down", 40), ("tap", "down", 40), ("tap", "a", 90),
            ("shot", "items"),
        ],
    },
    "battle_item": {
        "save": JP_SAVE,
        "steps": [
            ("tap", "start", 90), ("tap", "a", 90), ("tap", "a", 180), ("tap", "a", 60),
            ("move", "up", 3, 10, 30),
            # A palette change during the warp used to satisfy hold_until
            # before the final-floor banner was ready for input.
            ("move", "right", 4, 18, 40),
            ("tap", "a", 90),
            ("move", "up", 4, 24, 18),
            ("wait", 80),
            ("repeat", "a", 70, 90),
            ("shot", "battle"),
            ("tap", "b", 60),
            ("shot", "menu"),
            ("tap", "right", 40),
            ("tap", "a", 80),
            ("shot", "character"),
            ("tap", "down", 40),
            ("tap", "a", 90),
            ("shot", "items"),
            ("tap", "down", 50),
            ("shot", "item2"),
        ],
    },
}


def run_route(name, spec):
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    save = spec.get("save")
    state = spec.get("state")
    if save is not None:
        shutil.copyfile(save, ROM.with_suffix(".gbc.ram"))
    print(f"  loading ROM {ROM.name}", flush=True)
    pb = nd.new_emulator(ROM)
    try:
        if state is not None:
            with open(state, "rb") as fh:
                pb.load_state(fh)
        else:
            print("  advancing boot frames", flush=True)
            advance(pb, spec.get("boot_frames", 3200))
        print("  route start", flush=True)
        count = 0
        manifest = []
        for step in spec["steps"]:
            print(f"  step {step}", flush=True)
            kind = step[0]
            if kind == "tap":
                tap(pb, step[1], step[2] if len(step) > 2 else 30)
            elif kind == "hold":
                held(pb, step[1], step[2], step[3] if len(step) > 3 else 18)
            elif kind == "hold_until":
                prev = pb.screen.image.tobytes()
                for _ in range(step[3]):
                    held(pb, step[1], step[2])
                    cur = pb.screen.image.tobytes()
                    if sum(1 for a, b in zip(prev, cur) if a != b) > step[4]:
                        break
                    prev = cur
            elif kind == "repeat":
                for _ in range(step[2]):
                    tap(pb, step[1], step[3] if len(step) > 3 else 30)
            elif kind == "move":
                for _ in range(step[2]):
                    held(pb, step[1], step[3], step[4] if len(step) > 4 else 18)
            elif kind == "wait":
                advance(pb, step[1])
            elif kind == "shot":
                path = out / f"f{count:03d}_{step[1]}.png"
                pb.screen.image.save(path)
                manifest.append(f"{path.name}\t{step[1]}")
                print(f"  {path.relative_to(ROOT)}")
                count += 1
            else:
                raise ValueError(f"unknown step {step!r}")
        (out / "manifest.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
        print(f"== {name}: {count} shot(s) in {out.relative_to(ROOT)}")
    finally:
        pb.stop(save=False)
        ram = ROM.with_suffix(".gbc.ram")
        if save is not None and ram.exists():
            ram.unlink()


def main():
    global ROM
    ap = argparse.ArgumentParser()
    ap.add_argument("--route", action="append", help="route name (repeatable)")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--save", type=Path, help="override the route's battery save (for save-specific QA)")
    ap.add_argument("--rom", type=Path, default=ROM,
                    help="ROM to test (defaults to main VWF build build/topnd_en_vwf.gbc)")
    args = ap.parse_args()
    ROM = args.rom.resolve()
    if args.list:
        for name, spec in ROUTES.items():
            print(f"{name:16s} {spec.get('save') or spec.get('state')}")
        return 0
    names = list(ROUTES) if args.all else (args.route or [])
    if not names:
        ap.error("give --route NAME, --all, or --list")
    for name in names:
        if name not in ROUTES:
            ap.error(f"unknown route {name!r}; use --list")
        spec = dict(ROUTES[name])
        if args.save is not None:
            if not args.save.is_file():
                ap.error(f"save file does not exist: {args.save}")
            spec["save"] = args.save.resolve()
            spec.pop("state", None)
        run_route(name, spec)
    return 0


if __name__ == "__main__":
    sys.exit(main())
