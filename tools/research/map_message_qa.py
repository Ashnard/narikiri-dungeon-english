"""Compare every reviewed map page with the reference renderer in PyBoy."""
import argparse
import sys
from PIL import Image, ImageDraw

import nd
from audit_map_text import ROOT, verified_starts
sys.path.insert(0, str(ROOT / "tools"))
import dialogue_case
import insert
import vwf_rom_harness as h


def run(rom):
    out = ROOT / "work/qa/map_messages" / rom.stem
    out.mkdir(parents=True, exist_ok=True)
    entries = dialogue_case.redirected({r[2]: r[4] for r in insert.load_translations()})
    pb = nd.new_emulator(rom)
    mem = pb.memory
    screens, failures = [], []
    try:
        for address in verified_starts(insert.ROM.read_bytes()):
            with (ROOT / "work/vwf/control_prefix_entry.state").open("rb") as stream:
                pb.load_state(stream)
            mem[0xC9BC:0xC9C0] = b"DIO\0"
            mem[0xCA18:0xCA1C] = b"MEL\0"
            mem[0xC706:0xC709] = [address // 16384, address % 256, 64 + address // 256 % 64]
            pb.register_file.PC = 0x4086
            text = entries.get(address, " Gold Button is now yours.|")
            text = text.replace("{03D9}", "").replace("{04D9}", "Dio").replace("{04DA}", "Mel")
            for page, line in enumerate(text.rstrip("|").split("|"), 1):
                # A space that crosses pixel 128 is consumed by the game
                # when wrapping, before the first glyph of row two.
                first, second = h.wrapped_lines(text=line)
                expected = b"".join(h.golden_tiles(first + "{01}" + second.lstrip())[:31])
                tag = f"{address:06X}_{page}"
                for frame in range(160):
                    pb.tick(1, True)
                    actual = bytes(mem[0x8E00:0x8F00]) + bytes(mem[0x8F10:0x9000])
                    if actual == expected:
                        pb.tick(2, True)
                        break
                else:
                    failures.append((tag, line))
                image = pb.screen.image.copy()
                image.save(out / (tag + ".png"))
                screens.append((tag, image.crop((0, 104, 160, 144))))
                if failures and failures[-1][0] == tag:
                    break
                if page < len(text.rstrip("|").split("|")):
                    for _ in range(60):
                        if mem[0xFFD4] == 8:
                            break
                        pb.tick(1, False)
                    pb.button("a", 2)
    finally:
        pb.stop(save=False)
    sheet = Image.new("RGB", (672, ((len(screens)+3)//4)*62), "#e5e9ef")
    draw = ImageDraw.Draw(sheet)
    for i, (tag, image) in enumerate(screens):
        x, y = i % 4 * 168 + 4, i // 4 * 62
        draw.text((x, y), tag, fill="#102030")
        sheet.paste(image, (x, y+16))
    sheet.save(out / "pages.png")
    print(rom.name, len(screens), "pages,", len(failures), "failed", failures[:12])
    return not failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("versions", nargs="*", default=["vwf"])
    args = parser.parse_args()
    raise SystemExit(not all(run(ROOT / "build" / f"topnd_en_{v}.gbc") for v in args.versions))
