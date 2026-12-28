"""Run the two opening scripts via the game's scene dispatcher, without a save."""
import argparse
import hashlib
import sys
from pathlib import Path
import nd
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import opening_credits
from insert import ROM

# Reviewed PyBoy 2.9.0 RGB frames. Hash pixels independently of PNG compression.
EXPECTED = {
    "standard": "5aab71c799fbcfeee4ff5075c28e6fe2b6d4c91940fbbad02388f4b4e0baffdf",
    "alternate": "c2d18e1bc9083b66a0f2bf2b4a1ff909eb5308e0756b5d69157487d013b77367",
}


def run(rom, selector):
    data = rom.read_bytes()
    opening_credits.verify(data, ROM.read_bytes())
    out = ROOT / "work/qa/credits" / rom.stem
    out.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(rom)
    m = pb.memory
    scene = "alternate" if selector else "standard"
    table = 0x32C01 + 2 * selector
    script = int.from_bytes(data[table:table+2], "little")
    cards = 17 if selector else 16
    sheet = Image.new("RGB", (640, 144*((cards+3)//4)), "#202020")
    seen = set()
    started = False

    def select(_):
        nonlocal started
        if not started:
            started = True
            m[0xCAD5] = m[0xCAD4]
            m[0xD241] = selector
            m[0xCAD4] = 7

    pb.hook_register(13, 0x46C9, select, None)
    try:
        for _ in range(9000):
            pb.tick(1, False)
            if not started or m[0xCAD4] != 7 or m[0xD2C4] != 8:
                continue
            ptr = m[0xD2C2] + 256*m[0xD2C3]
            index, remainder = divmod(ptr - script - 14, 10)
            if remainder or not 0 <= index < cards or index in seen:
                continue
            pb.tick(1, True)
            frame = pb.screen.image.copy()
            y = 0 if index % 2 else 124
            if frame.crop((0, y, 160, y+20)).convert("L").getextrema()[1] < 180:
                continue
            seen.add(index)
            sheet.paste(frame, (index%4*160, index//4*144))
            if len(seen) == cards:
                break
    finally:
        pb.stop(save=False)
    sheet.save(out / f"{scene}.png")
    print(rom.name, scene, hex(script), len(seen), "of", cards)
    if len(seen) != cards:
        raise RuntimeError(f"Missing credit cards {set(range(cards)) - seen}")
    if hashlib.sha256(sheet.tobytes()).hexdigest() != EXPECTED[scene]:
        raise RuntimeError(f"Opening changed visually. Review {out / (scene + '.png')}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("versions", nargs="*", default=["vwf"])
    args = parser.parse_args()
    for version in args.versions:
        for choice in (0, 1):
            run(ROOT / "build" / f"topnd_en_{version}.gbc", choice)
