"""Replay isolated quest payouts in gbemu-cli from the shopper1 checkpoint.

Run in the Linux container with gbemu-cli alongside the translation checkout.
An optional request number selects one event. The original ROM and save are
never opened for writing. These tests bypass the normal quest prerequisites.
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
EMU = ROOT.parent / "gbemu-cli"
sys.path.insert(0, str(EMU / "cli/py"))
from gbemu import GBEmu

ROUTE = ROOT / "work/gbemu_jp_save_route"
CLERK = 0x7F69D
# Event bounds, local dialogue calls, GALD, visible item IDs and other grants.
CASES = {
    2: (0x94EE4, 0x94F1B, (0x911BF, 0x911D9, 0x911EB), 800, (110, 2), (208,)),
    3: (0x950C9, 0x9510F, (0x9185D, 0x91885, 0x91897), 2000, (109, 11, 13), (209,)),
    8: (0x95457, 0x95474, (0x921CA,), 400, (40,), ()),
    9: (0x9571C, 0x95799, (0x92640, 0x9264E, 0x926CA, 0x926F2, 0x92704), 850, (67,), (215,)),
    30: (0x958A2, 0x958DF, (0x929F9, 0x92A0C, 0x92A24), 9850, (63, 86), ()),
}


def balance(g):
    return int.from_bytes(g.mem_read(0xC8E3, 3), "little")


def inventory(g):
    packed = g.mem_read(0xC8E8, 120)
    return [(byte >> shift) & 15 for byte in packed for shift in (0, 4)]


def replay(number, path):
    start, end, calls, amount, items, extra = CASES[number]
    rom = bytearray((ROOT / "build/topnd_en_vwf.gbc").read_bytes())
    assert rom[CLERK:CLERK + 4] == bytes.fromhex("00 52 1a f0")
    event = rom[start:end]
    if number == 9:
        # The clerk room has no concert actors. Retain the two intervening
        # dialogue calls but omit stage effects and their frame waits.
        event = rom[start:0x95727] + rom[0x95735:0x95738] + rom[0x9576B:end]
        assert event[11:14] == bytes.fromhex("00 a0 26")
    for address in calls:
        operand = b"\x01" + (address - 0x90001).to_bytes(2, "little")
        assert event.count(operand) == 1, hex(address)
        event[event.index(operand)] = 0  # use the clerk's local dialogue call
    rom[CLERK:CLERK + len(event) + 1] = event + b"\xf0"
    path.write_bytes(rom)
    with GBEmu(str(EMU / "build/gbemu"), timeout=180) as g:
        g.load_rom(str(path), model="cgb", boot=str(EMU / "cli/bootroms/cgb_boot.bin"))
        g.snapshot_load(path=str(ROUTE / "shopper1.state"))
        g.mem_write(0xCCD1, b"\x24")
        initial = balance(g)
        before = inventory(g)
        for _ in range(32):
            g.input_press(["a"], frames=5, release=True)
            g.run_frames(140)
            if g.mem_read(0xCCDB, 2) == bytes(2) and balance(g) != initial:
                break
        else:
            raise RuntimeError(f"request {number} did not return to the shop")
        assert balance(g) == initial + amount, (number, balance(g))
        after = inventory(g)
        for item in items + extra:
            assert after[item] == before[item] + 1, (number, item, before[item], after[item])
        # Select SRAM only after all emulation is finished.
        g.mem_write(0x0100, b"\x0a")
        g.mem_write(0x4100, b"\x01")
        assert g.mem_read(0xBC6F + number, 1) == b"\x64", number
        print(f"request {number}: +{amount} GALD, +1 each {items + extra}, complete", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        for request in (map(int, sys.argv[1:]) if sys.argv[1:] else CASES):
            replay(request, Path(folder) / f"reward{request}.gbc")
