"""build_qol.py: the optional quality-of-life addon, applied on top of the finished English ROM.

It never touches the translation build. It reads build/topnd_en_vwf.gbc (or --source) and writes separate ROMs:

    qol    fast text, fast battles (hold START for normal speed), running by default (hold A to walk)
    plus   qol + half as many random encounters + double enemy EXP, CP and GALD (not the fixed CP bonus per battle)

    python -X utf8 tools/build_qol.py                       # build/topnd_en_qol.gbc and build/topnd_en_qol_plus.gbc
    python -X utf8 tools/build_qol.py --source build/topnd_en_rc6.gbc --bps 6
                                                            # the same, plus dist/ addon patches for that release

How each part works is in docs/qol-addon.md. Every write checks the bytes it replaces, and code caves must be empty.
"""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_bps  # noqa: E402
from insert import fix_checksum  # noqa: E402

SOURCE = ROOT / "build" / "topnd_en_vwf.gbc"
CAVE = None         # marks a site that must be all zeros

# (bank, CPU address, old bytes or CAVE, new bytes, why)
QOL = [
    # Text: the VBlank handler of text state 7 prints one queued glyph and then waits out the text-speed counter.
    # The cave ignores the counter and prints up to three glyphs per frame, stopping as soon as the state changes.
    (0x01, 0x4CDB, "F0 B6 E6", "C3 28 7A", "text state 7 -> cave"),
    (0x01, 0x7A28, CAVE,
     "06 03 "           # LD B,3
     "C5 CD E6 4C C1 "  # loop: PUSH BC; CALL print one record; POP BC
     "F0 D4 FE 07 C0 "  # LDH A,(state); CP 7; RET NZ
     "F0 44 FE 90 D8 FE 95 D0 "     # LDH A,(LY); RET unless 144 <= LY < 149: a late glyph would miss VBlank
     "05 20 EB C9",     # DEC B; JR NZ,loop; RET
     "text: three glyphs per frame"),
    # Running: the test of the held A button is inverted.
    (0x06, 0x60B7, "28 09", "20 09", "field: run unless A is held"),
    # Battle: one pass of the battle loop takes about 0.8 frame, so the CPU is the limit. The cave at 7BA0 runs the loop
    # in the Game Boy Color's double-speed mode. Music is driven by VBlank and keeps its tempo. A pass then ends early
    # enough in the frame for a second one, so the cave at 7B5A skips every other frame wait; START restores it.
    # Entry and exit run exactly once per battle, so the switch is a plain toggle. The game's own routine (01:446A,
    # boot only) polls the speed flag until it agrees, which hangs in emulators that misreport it (PyBoy 2.9).
    (0x46, 0x45A6, "CD B1 46", "CD A0 7B", "battle loop entry -> double speed"),
    (0x46, 0x45EC, "FA 47 CC", "CD A6 7B", "battle loop exit -> normal speed"),
    (0x46, 0x7BA0, CAVE,
     "CD B1 46 C3 AD 7B "           # entry: the replaced call; JP toggle
     "CD AD 7B FA 47 CC C9 "        # exit: CALL toggle; the replaced load; RET
     "F0 AA 0F D0 "                 # toggle: LDH A,(console); RRCA; RET NC: STOP would freeze an original Game Boy
     "C5 F0 FF 47 AF E0 FF E0 0F "  # PUSH BC; B = IE; IE = IF = 0
     "3E 30 E0 00 3E 01 E0 4D "     # joypad lines off; KEY1 = prepare
     "10 00 AF E0 00 E0 0F "        # STOP; joypad and IF = 0
     "78 E0 FF C1 C9",              # IE = B; POP BC; RET
     "battle: CPU speed"),
    (0x46, 0x4745, "21 AB FF", "C3 5A 7B", "battle frame wait -> cave"),
    (0x46, 0x7B5A, CAVE,
     "F0 B6 E6 08 20 06 "           # LDH A,(held); AND START; JR NZ,wait
     "F0 44 FE 48 38 0A "           # LDH A,(LY); CP 72; JR C,skip
     "21 AB FF CB DE CB E6 C3 4C 47 "   # wait: the replaced code, back to 474C
     "C3 5F 47",                    # skip: 475F, after the wait
     "battle: two passes per frame unless START is held"),
]

_SUM_TAIL = "42 4B E1 D1 F1 C9"     # LD B,D; LD C,E; POP HL; POP DE; POP AF; RET
PLUS = [
    (0x07, 0x7DA9, "79 EA 70 C9 C9", "C3 0C 7E C9 C9", "encounter steps -> cave"),
    (0x07, 0x7E0C, CAVE, "79 CB 27 30 02 3E FF EA 70 C9 C9",    # A = min(2 * steps, 255); store; RET
     "encounters: twice as many steps between fights"),
    *((0x44, at, _SUM_TAIL, "C3 A3 7B D1 F1 C9", f"battle {what} total -> cave")
      for at, what in ((0x411E, "EXP"), (0x4157, "CP"), (0x418E, "GALD"))),
    (0x44, 0x7BA3, CAVE,
     "42 4B CB 21 CB 10 30 03 01 FF FF "    # BC = DE * 2, saturated
     "E1 D1 F1 C9", "battle rewards: double"),
]
VARIANTS = {"qol": QOL, "qol_plus": QOL + PLUS}
LABELS = {"qol": "QOL", "qol_plus": "QOL Plus"}


def build(source, patches):
    image = bytearray(source)
    for bank, address, old, new, why in patches:
        at = bank * 0x4000 + address - 0x4000
        new = bytes.fromhex(new)
        # A cave must be empty with a margin on both sides, so it can never sit inside a zero-filled record.
        found, want = ((image[at - 1:at + len(new) + 16], None) if old is CAVE
                       else (image[at:at + len(bytes.fromhex(old))], bytes.fromhex(old)))
        if (want is None and any(found[1:])) or (want is not None and bytes(found) != want):
            raise SystemExit(f"{bank:02X}:{address:04X} is not as expected ({why}); is this the English VWF ROM?")
        image[at:at + len(new)] = new
    fix_checksum(image)
    return bytes(image)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--bps", type=int, metavar="NN", help="also write dist/ addon patches for release RCNN")
    args = parser.parse_args()
    source = args.source.read_bytes()
    print(f"source {args.source.name} sha1 {hashlib.sha1(source).hexdigest()}")
    for name, patches in VARIANTS.items():
        image = build(source, patches)
        out = ROOT / "build" / (f"topnd_en_{name}.gbc" if args.bps is None else f"topnd_en_rc{args.bps}_{name}.gbc")
        out.write_bytes(image)
        print(f"{out.relative_to(ROOT)} sha1 {hashlib.sha1(image).hexdigest()}, {len(patches)} patches")
        if args.bps is not None:
            patch = make_bps.encode(source, image)
            if make_bps.decode(patch, source) != image:
                raise SystemExit("BPS round trip failed")
            dist = ROOT / "dist" / f"Narikiri Dungeon GBC English RC{args.bps} - {LABELS[name]} addon.bps"
            dist.write_bytes(patch)
            print(f"  {dist.relative_to(ROOT)} ({len(patch)} bytes)")


if __name__ == "__main__":
    main()
