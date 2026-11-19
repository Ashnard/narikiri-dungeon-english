"""Survey saved PyBoy checkpoints for later story/dialogue scenes on the VWF build."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd  # noqa: E402

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
OUT = ROOT / "work" / "vwf" / "saved_state_survey"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    candidates = sorted((ROOT / "work").glob("*.state"))
    candidates += sorted((ROOT / "work" / "states").glob("*.state"))
    candidates += sorted((ROOT / "work" / "vwf").glob("*.state"))
    candidates += sorted((ROOT / "work" / "vwf" / "long_route").glob("*.state"))
    report = []
    for state in candidates:
        pb = nd.new_emulator(ROM)
        try:
            with state.open("rb") as stream:
                pb.load_state(stream)
            pb.tick(1, True)
            shot = OUT / f"{state.stem}.png"
            pb.screen.image.save(shot)
            record = {
                "state": str(state),
                "pc": f"{pb.register_file.PC:04X}",
                "rom_bank": int(pb.memory[0x2100]),
                "dialogue_state": int(pb.memory[0xFFD4]),
                "source_bank": int(pb.memory[0xC706]),
                "source_ptr": f"{pb.memory[0xC708]:02X}{pb.memory[0xC707]:02X}",
                "scx": int(pb.memory[0xFF43]),
                "scy": int(pb.memory[0xFF42]),
                "lcdc": int(pb.memory[0xFF40]),
                "wx": int(pb.memory[0xFF4B]),
                "wy": int(pb.memory[0xFF4A]),
                "image": str(shot),
            }
            report.append(record)
            print(json.dumps(record))
        except Exception as error:  # noqa: BLE001
            record = {"state": str(state), "error": str(error)}
            report.append(record)
            print(json.dumps(record))
        finally:
            pb.stop(save=False)
    (OUT / "survey.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
