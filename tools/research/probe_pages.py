"""Walk a saved Valhalla checkpoint through its dialogue/shop pages and record what fired.

Discovery helper: unlike the verify_* scripts this does not know the expected pages. It loads a
state, presses a scripted sequence of buttons, and follows the text engine until control returns
to movement. Each page records the glyph-hook source bank/pointer (the real text address, not the
event-script pointer in C706 at page open) and the text reconstructed from the glyph codes.

    python -X utf8 tools/research/probe_pages.py --state work/vwf/valhalla_door_eagle.state \
        --tag eagle --start "a,up*4,a"
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/research")]
import nd
import vwf_rom_harness as harness


def state(pb):
    return int(pb.memory[0xFFD4])


def source(pb):
    return (int(pb.memory[0xC706]), int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "build/topnd_en_vwf.gbc")
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--tag", default="probe")
    parser.add_argument("--out", type=Path, default=ROOT / "work/vwf/probe_pages")
    parser.add_argument("--start", default="a",
                        help="buttons to press first; a list such as 'a,up*3,a'")
    parser.add_argument("--hold", type=int, default=16,
                        help="frames each movement button is held (the explorer uses 16)")
    parser.add_argument("--max-pages", type=int, default=80)
    parser.add_argument("--save-end", type=Path, default=None,
                        help="write the state after the conversation so exploration can continue")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    harness.full_dispatch_routine()
    harness.live_flush_routine()
    harness.live_glyph_routine(harness.WORD_MEASURE_ADDR, harness.PAGE_DRAWN)
    harness.marker_check_routine()
    glyph_map = harness.glyph_for_encoded_code()

    pb = nd.new_emulator(args.rom)
    glyphs = []

    def glyph_hook(_context):
        old = pb.memory[0xFF70] & 7
        pb.memory[0xFF70] = harness.VWF_WRAM_BANK
        active = int(pb.memory[harness.PAGE_ACTIVE])
        line = int(pb.memory[harness.LINE])
        pb.memory[0xFF70] = old or 1
        glyphs.append({"code": int(pb.register_file.B), "active": active, "line": line,
                       "bank": int(pb.memory[0xC706]),
                       "ptr": int(pb.memory[0xC707]) | (int(pb.memory[0xC708]) << 8)})

    events_out = []
    try:
        with args.state.open("rb") as state_file:
            pb.load_state(state_file)
        initial_state = state(pb)
        # Hook before the first press: the opening page's glyphs are fetched before
        # the loop below starts.
        pb.hook_register(5, 0x40BB, glyph_hook, None)
        for step in args.start.split(","):
            step = step.strip()
            if not step:
                continue
            button, _, count = step.partition("*")
            for _ in range(int(count) if count else 1):
                if button == "a":
                    nd.press(pb, button, wait=12)
                else:
                    pb.button_press(button)
                    pb.tick(args.hold, True)
                    pb.button_release(button)
                    pb.tick(16, True)
        pb.tick(30, True)
        pb.screen.image.save(args.out / f"{args.tag}_after_moves.png")

        for index in range(args.max_pages):
            value = None
            for _ in range(3600):
                pb.tick(1, False)
                value = state(pb)
                if value in (0, 1, 8):
                    break
            if value not in (8, 1):
                break
            if value == 1:
                # A yes/no or shop choice: take the default (first) option and keep walking.
                events_out.append({"page": index + 1, "choice": True})
                pb.tick(20, True)
                pb.screen.image.save(args.out / f"{args.tag}_choice_{index + 1:02}.png")
                nd.press(pb, "a", wait=12)
                continue
            pb.tick(30, True)
            name = f"{args.tag}_{index + 1:02}"
            pb.screen.image.save(args.out / f"{name}.png")
            events = glyphs[:]
            glyphs.clear()
            lines = ["", ""]
            for event in events:
                lines[max(0, min(event["line"], 1))] += glyph_map.get(event["code"], "?")
            first = events[0] if events else None
            events_out.append({
                "page": index + 1,
                "script": "%02X_%04X" % source(pb),
                "first_bank": first["bank"] if first else None,
                "first_ptr": "%04X" % first["ptr"] if first else None,
                "glyphs": len(events),
                "vwf_glyphs": sum(1 for event in events if event["active"] == 0x5A),
                "text": "\n".join(line.rstrip() for line in lines).rstrip("\n"),
                "shot": f"{name}.png",
            })
            nd.press(pb, "a", wait=12)
        pb.tick(120, True)
        pb.screen.image.save(args.out / f"{args.tag}_end.png")
        if args.save_end is not None:
            args.save_end.parent.mkdir(parents=True, exist_ok=True)
            with args.save_end.open("wb") as state_file:
                pb.save_state(state_file)
        report = {"rom_sha1": hashlib.sha1(args.rom.read_bytes()).hexdigest(),
                  "state": str(args.state), "initial_state": initial_state,
                  "pages": events_out, "final_state": state(pb)}
        (args.out / f"{args.tag}.json").write_text(json.dumps(report, indent=2, ensure_ascii=False),
                                                   encoding="utf-8")
        print(json.dumps(report, indent=2, ensure_ascii=False))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    main()
