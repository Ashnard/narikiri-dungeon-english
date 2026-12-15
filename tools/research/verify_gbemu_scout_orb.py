"""Exercise the Scout Orb in a disposable gbemu-cli session after the Dingo fight."""
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EMU = ROOT.parent / "gbemu-cli"
sys.path.insert(0, str(EMU / "cli/py"))
from gbemu import GBEmu


def run(g, out):
    def press(key):
        g.input_press([key], frames=5, release=True)
        g.run_frames(100 if key in ("a", "b") else 14)

    g.snapshot_load(path=str(ROOT / "work/gbemu_jp_save_route/dingoreward0.state"))
    # Item 105 occupies the high nibble. Preserve the Dark Bottle count.
    packed = (g.mem_read(0xC91C, 1)[0] & 15) | 16
    g.mem_write(0xC91C, bytes([packed]))
    for key in "b down down a a down a down a".split():
        press(key)
    assert g.mem_read(0xC706, 3) == bytes.fromhex("02 fc 74"), "missing rate menu"
    g.snapshot_save(name="mid")
    for label, move, expected in [("low", "up", 1), ("mid", None, 0),
                                  ("high", "down", 2), ("cancel", "down", 0)]:
        g.snapshot_load(name="mid")
        if move:
            press(move)
        press("b" if label == "cancel" else "a")
        assert g.mem_read(0xC973, 1) == bytes([expected]), label
        assert g.mem_read(0xC91C, 1) == bytes([packed]), "orb consumed"
        press("a")
        assert g.mem_read(0xC706, 3) == bytes.fromhex("02 fc 74"), label
        g.screenshot_png(str(out / f"{label}.png"), scale=2)
        print(label, expected, flush=True)


if __name__ == "__main__":
    output = ROOT / "work/scout_orb"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder, GBEmu(str(EMU / "build/gbemu"), timeout=180) as game:
        rom = shutil.copyfile(ROOT / "build/topnd_en_vwf.gbc", Path(folder) / "orb.gbc")
        game.load_rom(str(rom), model="cgb", boot=str(EMU / "cli/bootroms/cgb_boot.bin"))
        run(game, output)
