"""Trace the natural pet-question choice widget after its prompt is displayed."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]
import nd


def main():
    out = ROOT / "work" / "vwf"
    pb = nd.new_emulator(ROOT / "build" / "topnd_en_vwf.gbc")
    events = []
    recording = False
    try:
        for bank, address, label in ((11, 0x6FDE, "widget11_call"), (11, 0x6FE4, "widget11_return"),
                                     (13, 0x4748, "widget13_call"), (13, 0x474E, "widget13_return"),
                                     (5, 0x4250, "label_draw")):
            def hook(_, name=label):
                if len(events) < 30:
                    events.append({"label": name, "frame": pb.frame_count,
                                   "state": pb.memory[0xFFD4], "bank": pb.memory[0x4000],
                                   "source": f"{pb.memory[0xC706]:02X}:{pb.memory[0xC708]:02X}{pb.memory[0xC707]:02X}",
                                   "text_map": bytes(pb.memory[0x99CE:0x99DE]).hex(),
                                   "c6_text": bytes(pb.memory[0xC6CA:0xC6EA]).hex()})
            pb.hook_register(bank, address, hook, None)
        for address in (0x0E16, 0x0EA2, 0x0FCF, 0x1014, 0x1140):
            def copy_hook(_, at=address):
                dest = (pb.register_file.D << 8) | pb.register_file.E
                if recording and 0x9800 <= dest < 0x9C00:
                    events.append({"label": f"copy_{at:04X}", "frame": pb.frame_count,
                                   "dest": f"{dest:04X}", "source": f"{pb.register_file.HL:04X}",
                                   "bc": f"{pb.register_file.B:02X}{pb.register_file.C:02X}",
                                   "bank": pb.memory[0xFFCE]})
            pb.hook_register(0, address, copy_hook, None)
        with (out / "cold_story_english" / "pet_prompt_entry.state").open("rb") as stream:
            pb.load_state(stream)
        pb.tick(600, True)
        recording = True
        before = bytes(pb.memory[0x99CE:0x99DE])
        pb.button_press("a")
        for frame in range(126):
            pb.tick(1, False)
            if frame == 5:
                pb.button_release("a")
            current = bytes(pb.memory[0x99CE:0x99DE])
            if current != before:
                events.append({"label": "text_map_changed", "frame": frame,
                               "pc": f"{pb.register_file.PC:04X}", "bank": pb.memory[0x4000],
                               "state": pb.memory[0xFFD4], "before": before.hex(), "after": current.hex()})
                before = current
        pb.tick(1, True)
        pb.screen.image.save(out / "choice_redraw_trace.png")
        (out / "choice_redraw_trace.json").write_text(json.dumps(events, indent=2), encoding="utf-8")
        print(json.dumps(events, indent=2))
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    main()
