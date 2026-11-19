"""Replay the final prologue paragraph in Japanese and VWF from a shared dispatch state."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
import nd


def main():
    out = ROOT / "work" / "vwf"
    reports = []
    for label, rom in (("japanese", ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"),
                       ("english", ROOT / "build" / "topnd_en_vwf.gbc")):
        pb = nd.new_emulator(rom)
        try:
            with (out / "prologue_transition_entry.state").open("rb") as stream:
                pb.load_state(stream)
            pages, advances = [], 0
            last_key = None
            idle = 0
            for frame in range(7200):
                pb.tick(1, False)
                state = pb.memory[0xFFD4]
                pointer = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
                key = (state, pb.memory[0xC706], pointer)
                if state == 8 and key != last_key:
                    pages.append({"frame": frame, "source": f"{key[1]:02X}:{pointer:04X}"})
                    pb.button_press("a")
                    advances = 6
                    last_key = key
                elif state != 8:
                    last_key = None
                if advances:
                    advances -= 1
                    if not advances:
                        pb.button_release("a")
                idle = idle + 1 if state == 1 else 0
                if idle >= 900:
                    break
            pb.tick(1, True)
            path = out / f"prologue_transition_{label}.png"
            pb.screen.image.save(path)
            reports.append({"rom": label, "pages": pages, "final_state": pb.memory[0xFFD4],
                            "final_source": f"{pb.memory[0xC706]:02X}:{pointer:04X}",
                            "pc": f"{pb.register_file.PC:04X}", "image": str(path)})
        finally:
            pb.stop(save=False)
    (out / "prologue_transition_comparison.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
