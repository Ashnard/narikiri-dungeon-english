"""Headless issue 2 fixtures. Run after build.py and build_qol.py with the project's PyBoy runtime.

Uses the costume regression battery save and the local text dispatcher checkpoint.
"""
import io
from pathlib import Path
import sys
import shutil
import nd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from qa_routes import tap, advance, VWF_COSTUME_SAVE
import label_tiles
import vwf_rom_harness as harness

out = ROOT / "work" / "qa" / "issue2"
out.mkdir(parents=True, exist_ok=True)


def run(version):
    rom = out / (version + ".gbc")
    shutil.copyfile(ROOT / "build" / f"topnd_en_{version}.gbc", rom)
    shutil.copyfile(VWF_COSTUME_SAVE, rom.with_suffix(".gbc.ram"))
    pb = nd.new_emulator(rom)
    m, r = pb.memory, pb.register_file

    font = label_tiles.Font(harness.font_tables(label_tiles.make_font_vwf.MENU))

    def expect(x, y, text, cells, face=font):
        # Read the rendered LCD pixels, including any intervening blank tiles.
        screen = pb.screen.image.convert("L")
        for i, tile in enumerate(face.picture(text, cells)):
            rows = bytes(sum((screen.getpixel((x + 8*i + j, y + k)) < 180) << (7-j)
                             for j in range(8)) for k in range(8))
            assert rows == tile[::2], (version, text, i, rows.hex(), tile[::2].hex())

    def shot(name):
        if name not in ("field", "water"):
            # The fixture bypasses the pause-menu exit. Hide its leftover party sprites.
            m[0xff40] &= 0xfd
            advance(pb, 2)
        pb.screen.image.save(out / f"{version}_{name}.png")
        if version == "rc8":
            return
        if name == "scholar":
            expect(8, 8, "Wear", 3)
            expect(80, 8, "On", 2)
            expect(104, 8, "Off", 2)
            expect(128, 8, "Book", 3)
            expect(16, 128, "Scholar", 4)
        if name in ("price", "return"):
            expect(16, 24, "Make", 3)
            for y in (64, 80, 96):
                for x in range(80, 120, 8):
                    assert pb.screen.image.convert("L").crop((x, y, x+8, y+8)).histogram()[0] == 4
        if name == "make":
            expect(80, 40, "Make", 3)
            expect(120, 40, "Back", 3)

    def invoke(code):
        # Execute far calls in WRAM and wait in a JR loop, leaving the ROM intact.
        data = bytes.fromhex(code + " 18 fe")
        m[0xcf00:0xcf00+len(data)] = data
        r.PC = 0xcf00
        advance(pb, 40)
        if r.PC == 0x409d:
            # The menu scheduler normally acknowledges the sprite refresh.
            m[0xffab] |= 2
            advance(pb, 50)
        assert r.PC == 0xcf00 + len(data) - 2, hex(r.PC)

    try:
        advance(pb, 600)
        for key, wait in zip("a start a a a".split(), (60,60,60,120,60)):
            tap(pb, key, wait)
        tap(pb, "b", 100)
        shot("field")
        state = io.BytesIO()
        pb.save_state(state)
        m[0xd4b7] = 1
        invoke("cd f7 04 30 50 08")
        shot("change")
        m[0xd815] = 0
        m[0xd7b4:0xd7ba] = [1, 5, 9, 2, 4, 28]  # Scholar in slot six
        m[0xd6f4:0xd7b4] = bytes(192)
        draw = "cd f9 0d 11 00 00 01 12 14 cd f7 04 28 4c 0a cd f9 0d"
        invoke("cd f7 04 6e 5c 08 " + draw)
        shot("scholar")
        state.seek(0)
        pb.load_state(state)
        invoke("cd f7 04 02 40 0c")
        shot("tailor")
        m[0xd784] = m[0xd788] = 9
        m[0xd7cc] = 3
        m[0xd7cd] = 0
        m[0xd7ce] = 1
        m[0xd78c:0xd78f] = [1, 5, 10]  # Trainee, Fighter, Fire Mage
        m[0xd6f1] = 5
        m[0xd6f3] = 10
        m[0xd6f2] = 2
        m[0xd7cf] = 2
        invoke("cd f7 04 95 4d 0c cd f7 04 24 4b 0c cd f7 04 55 4a 0c " + draw)
        shot("price")
        invoke("fb cd f7 04 25 44 0c")
        shot("make")
        invoke("fb cd f7 04 30 45 0c")
        shot("return")
        if version == "rc8":
            return
        with (ROOT / "work/vwf/control_prefix_entry.state").open("rb") as stream:
            pb.load_state(stream)
        # Re-enter before the redirect lookup using the actual event pointer.
        lo, hi, bank = rom.read_bytes()[0x1d2e3:0x1d2e6]
        assert (bank, hi, lo) == (0x21, 0x7d, 7)
        m[0xc706:0xc709] = [bank, lo, hi]
        r.PC = 0x4086
        dialogue = label_tiles.Font(harness.font_tables(label_tiles.make_font_vwf.DIALOGUE))
        # QOL advances this scene sooner. Wait for both complete LCD rows.
        for frame in range(150):
            advance(pb, 1)
            try:
                expect(16, 112, "Water Cave:", 10, dialogue)
                expect(16, 128, "Entrance", 10, dialogue)
            except AssertionError:
                if frame == 149:
                    raise
            else:
                break
        shot("water")
    finally:
        pb.stop(save=False)


if __name__ == "__main__":
    for version in ("rc8", "vwf", "qol", "qol_plus"):
        run(version)
        print(version, "screens saved to", out)
