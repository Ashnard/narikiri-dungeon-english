"""Run the two opening scripts via the game's scene dispatcher, without a save."""
import argparse
from pathlib import Path
import nd
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def preview_english(pb, data):
    """Test the localization option in PyBoy only. Keep the character and timing commands."""
    jobs = {
        0x6989: "DREW THE HEROES", 0x699A: "WROTE THE STORY",
        0x69A7: "SET FIGHTER STATS", 0x69BA: "MADE THE GAME RUN",
        0x69CB: "DREW THE GAME ART", 0x69D9: "WROTE THE MUSIC",
        0x69E5: "MADE THE GB SING", 0x69F8: "DID A BIT OF EACH",
    }
    for i in range(16):
        at = 0x328E1 + 10*i
        names = 0x32698 + 10*i + 2
        # Share the original English spelling by changing the name pointer.
        for n in range(2):
            pb.memory[12, at - 0x2C000 + 2+n] = data[names+n]
    # Use the now-unused Japanese name area for the English role strings.
    cursor = 0x6A15
    for role, text in jobs.items():
        assert len(text) <= 18 and cursor + len(text) < 0x6B3F
        for i in range(16):
            at = 0x328E1 + 10*i
            if int.from_bytes(data[at:at+2], "little") == role:
                pb.memory[12, at - 0x2C000] = cursor & 255
                pb.memory[12, at - 0x2C000 + 1] = cursor >> 8
        for char in text.encode("ascii") + b"\0":
            pb.memory[12, cursor] = char
            cursor += 1


def run(rom, selector, preview=False):
    data = rom.read_bytes()
    out = ROOT / "work/qa/credits" / rom.stem
    out.mkdir(parents=True, exist_ok=True)
    pb = nd.new_emulator(rom)
    m = pb.memory
    scene = "alternate" if selector else "standard"
    if preview:
        preview_english(pb, data)
        scene = "english_preview"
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="show an English option in memory only")
    parser.add_argument("versions", nargs="*", default=["vwf"])
    args = parser.parse_args()
    for version in args.versions:
        for choice in ((1,) if args.preview else (0, 1)):
            run(ROOT / "build" / f"topnd_en_{version}.gbc", choice, args.preview)
