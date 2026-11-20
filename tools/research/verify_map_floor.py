"""Verify the dungeon map's floor indicator renders English.

The map screen prints "<n>かい / <total>" under the place name. The layout is chosen per area (byte table at 0x65E9)
and drawn by five fixed tile runs at 0x666A whose tiles (0x38..0x41) are loaded from the 10 font codes at 0x6680.
`script/repoints.py` rewrites both blocks: "2かい / 8" now reads "2F / 8", and the entrance/basement/area/floor
layouts read ENTR / B / ARE / FLR.

This drives a real in-dungeon checkpoint, pokes the area and floor index for each layout, opens the map with START and
decodes the row the game actually wrote into the tilemap (0x9821..0x9833). No screenshot eyeballing.

    PYTHONPATH=work/pylibs $RUNTIME_PY -X utf8 tools/research/verify_map_floor.py \
        --rom build/topnd_en_vwf.gbc --state work/vwf/tw8_end.state
"""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/research")]

import nd  # noqa: E402

# (tag, area id, floor index, the row the game must write).  The name cells (0x30..0x37) decode as '#' and the
# right border tile (0x28) as '?'; everything else is the visible text.
CASES = [
    ("witch", 9, 1, "########    2F / 8?"),
    ("entrance", 9, 0, "########   ENTR/ 8?"),
    ("basement", 10, 2, "########  B 2F / 9?"),
    ("area", 16, 2, "########  ARE 3/16?"),
    ("floor", 23, 2, "########  FLR 3/60?"),
]

DIGITS = {0x00: " ", 0x20: " ",
          0x14: "/", 0x15: "0", 0x16: "1", 0x17: "2", 0x18: "3", 0x19: "4",
          0x1A: "5", 0x1B: "6", 0x1C: "7", 0x1D: "8", 0x1E: "9", 0x1F: ":"}
FLOOR = "ENTRFARLFB"          # slots 0x38..0x41, from the codes at 0x6680


def decode_row(pb):
    out = []
    for x in range(19):
        tile = int(pb.memory[0x9821 + x])
        if 0x30 <= tile <= 0x37:
            out.append("#")
        elif 0x38 <= tile <= 0x41:
            out.append(FLOOR[tile - 0x38])
        else:
            out.append(DIGITS.get(tile, "?"))
    return "".join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "build" / "topnd_en_vwf.gbc")
    parser.add_argument("--state", type=Path, default=ROOT / "work" / "vwf" / "tw8_end.state")
    parser.add_argument("--out", type=Path, default=ROOT / "work" / "vwf" / "map_floor_check")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    sha1 = hashlib.sha1(args.rom.read_bytes()).hexdigest()
    print(f"rom {args.rom} sha1 {sha1}")

    failures = 0
    for tag, area, floor, expected in CASES:
        pb = nd.new_emulator(str(args.rom))
        with args.state.open("rb") as state_file:
            pb.load_state(state_file)
        pb.memory[0xCCEF] = area
        pb.memory[0xCCF1] = floor
        nd.press(pb, "start", hold=3, wait=0)
        pb.tick(40, True)
        got = decode_row(pb)
        pb.screen.image.save(args.out / f"{tag}.png")
        pb.stop(save=False)
        ok = got == expected
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {tag:8} area {area:2} floor {floor}: {got!r}")
        if not ok:
            print(f"     expected {expected!r}")

    print(f"{len(CASES) - failures}/{len(CASES)} layouts render")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
