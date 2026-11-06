"""ramdump.py: full memory dump of a chosen game moment, for offline analysis.

Writes, for the given key sequence: screen PNG, WRAM dump (every bank), VRAM (banks 0 and 1), OAM, HRAM,
CPU registers and the current bank/wram bank registers.
"""
import json
import sys
from pathlib import Path

from PIL import Image
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work" / "ramdump"
OUT.mkdir(parents=True, exist_ok=True)


def tick(pb, n):
    for _ in range(n):
        pb.tick(1, True)


def press(pb, button, hold=6, wait=40):
    pb.button_press(button)
    tick(pb, hold)
    pb.button_release(button)
    tick(pb, wait)


def main():
    rom = Path(sys.argv[1])
    name = sys.argv[2]
    start_frames = int(sys.argv[3]) if len(sys.argv) > 3 else 3200
    keys = sys.argv[4:]
    pb = PyBoy(str(rom), window="null", sound_emulated=False)
    pb.set_emulation_speed(0)
    tick(pb, start_frames)
    for k in keys:
        press(pb, k)
    tick(pb, 150)
    d = OUT / name
    d.mkdir(exist_ok=True)
    pb.screen.image.resize((480 * 3, 432 * 3), Image.NEAREST).save(d / "shot.png")
    lcd = pb.memory.__reduce__()[2][0].lcd
    wram = b"".join(bytes(getattr(lcd, f"WRAM{i}")) for i in range(8))
    (d / "wram.bin").write_bytes(wram)
    vram = bytes(lcd.VRAM0) + bytes(lcd.VRAM1)
    (d / "vram.bin").write_bytes(vram)
    (d / "hram.bin").write_bytes(bytes(pb.memory[0xFF80:0xFFFF]))
    (d / "oam.bin").write_bytes(bytes(pb.memory[0xFE00:0xFEA0]))
    regs = {name_: pb.memory[a] for name_, a in {"LCDC": 0xFF40, "STAT": 0xFF41, "SCY": 0xFF42, "SCX": 0xFF43,
                                                 "LY": 0xFF44, "WY": 0xFF4A, "WX": 0xFF4B, "VBK": 0xFF4F,
                                                 "SVBK": 0xFF70, "KEY1": 0xFF4D, "IF": 0xFF0F, "IE": 0xFFFF}.items()}
    regs["PC"] = pb.register_file.PC if hasattr(pb, "register_file") else None
    regs["SP"] = pb.register_file.SP if hasattr(pb, "register_file") else None
    regs["A"] = pb.register_file.A if hasattr(pb, "register_file") else None
    regs["HL"] = pb.register_file.HL if hasattr(pb, "register_file") else None
    (d / "regs.json").write_text(json.dumps(regs, indent=1), encoding="utf-8")
    pb.stop(save=False)
    print("wrote", d, regs)


if __name__ == "__main__":
    main()
