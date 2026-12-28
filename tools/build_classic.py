"""build_classic.py: assemble the 2 MiB classic base build/topnd_en.gbc from the Japan dump plus script/translations.txt.

This is the classic-font stage. The main build is `tools/build.py`, which runs this script automatically and
then applies the VWF renderer to emit the 4 MiB main build `build/topnd_en_vwf.gbc`. The classic base at
`build/topnd_en.gbc` is still used as the intermediate for the VWF build, for historical 2 MiB Beta snapshots
and for the structural guards in tools/check.py.

Checks the dump against rom.sha1 first, then applies every translation with tools/insert.py's rules (verified
character set, byte-count fit, ROM/script agreement), applies the code patches below and rewrites both cartridge
checksums.

    python -X utf8 tools/build_classic.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable

# The cartridge title field stays exactly as the Japan dump has it (`TOPNARIKIRIAN6J` + 0x80 at 0x134). It is part of
# the dump's header, so leaving it alone keeps the patch a pure translation; the release is named on the patch file and
# in the docs instead (D31).

# Code patches, applied after the text: (file offset, expected byte, new byte, why).
#
# The line-wrap rule lives in bank 5 around 0x140A2:
#     CP 0xA1          ; is the character 。 ?
#     CP 0xA4          ; is it 、 ?
#     LD C,0x11        ; punctuation may overhang by one column (17)
#     LD C,0x10        ; everything else wraps at 16
#     LD A,(0xC705)    ; current column
#     CP C
#     JP NC,0x4106     ; wrap when column >= C
#
# The box is 20 tiles wide. Reading the tile map while it is open shows the border on column 0 and column 19, with text
# starting at column 2 - so the interior is columns 2..18, i.e. SEVENTEEN columns, not eighteen. A wrap of 18 overwrote
# the right border on every full line (a visible gap in the frame, confirmed by zooming a screenshot); 17 is the true
# maximum, and still one more than the original 16.
#
# How this was found, after thirteen failed pattern searches: patch EVERY `LD C,0x10` in the ROM at once, rebuild, and
# read the prologue's first line back from the tile map (tools/research/wrap_bulk.py). That moved the wrap, and
# tools/research/wrap_bisect2.py halved the 45 candidate sites until one remained. tools/page_check.LINE, fix_wraps,
# wrap_batch and wrap_apply all read that one constant now, after three of them drifted apart.
WRAP18 = False

CODE_PATCHES = [
    (0x140AF, 0x10, 0x11, "line wrap 16 -> 17 columns (box interior is cols 2..18)"),
    (0x140AB, 0x11, 0x12, "punctuation overhang 17 -> 18 columns"),
] if WRAP18 else []


# The full stop. The dialogue font has no ASCII period: the corpus writes "." and insert.ENGLISH maps it to 0xA1,
# which is the Japanese 。 glyph (a small ring). Its tile is one 8x8 2bpp glyph at 0xAA31B, found by searching the ROM
# for the ring's bitmap (it is the only copy), so replacing those 16 bytes turns every full stop the game draws - in
# dialogue, in the menus and in item descriptions - into a period. Residual Japanese text that ends in 。 now ends in a
# period, which reads correctly until those strings are translated.
PERIOD_GLYPH = 0xAA31B
PERIOD_OLD = bytes.fromhex("00000000000000000000606090906060")
PERIOD_NEW = bytes.fromhex("00000000000000000000000030303030")   # a 2x2 dot on the baseline


def apply_code_patches(image):
    for offset, old, new, why in CODE_PATCHES:
        got = image[offset]
        if got != old:
            raise SystemExit(f"code patch at {offset:#08x} expected {old:#04x}, found {got:#04x} ({why})")
        image[offset] = new
    got = bytes(image[PERIOD_GLYPH:PERIOD_GLYPH + 16])
    if got != PERIOD_OLD:
        raise SystemExit(f"period glyph at {PERIOD_GLYPH:#08x} expected the 。 ring, found {got.hex()}")
    image[PERIOD_GLYPH:PERIOD_GLYPH + 16] = PERIOD_NEW
    print(f"== applied {len(CODE_PATCHES)} code patch(es) and the period glyph")


def run(script, *args):
    cmd = [PY, "-X", "utf8", str(ROOT / "tools" / script), *args]
    result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    sys.stdout.write(result.stdout)
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        raise SystemExit(f"{script} failed (exit {result.returncode})")
    return result.stdout


def main():
    print("== checking the dump")
    run("check_rom.py")
    print("== applying translations")
    run("insert.py")
    print("== applying menu screens")
    run("menu_patch.py")
    print("== re-lettering the shop glyph list")
    run("shop_list.py", "--apply")
    print("== translating the battle vocabulary")
    run("name_patch.py")
    print("== translating the map screen's place names")
    run("repoint.py", "--apply")
    print("== writing the costume names")
    run("costume_names.py")
    print("== writing the typed answers")
    run("quiz_answers.py")
    print("== redrawing the title's subtitle box")
    run("title_art.py", "--apply")
    print("== padding the costume-form descriptions")
    run("form_descriptions.py")
    out = ROOT / "build" / "topnd_en.gbc"
    if not out.is_file():
        raise SystemExit("build produced no output")

    image = bytearray(out.read_bytes())
    apply_code_patches(image)
    # insert.py fixes the header checksum for the text; the menu and code patches above change bytes after that, so the
    # checksum has to be recomputed last or the build ships with a stale one.
    sys.path.insert(0, str(ROOT / "tools"))
    import insert
    import quest_memo
    quest_memo.apply(image, insert.encode, insert.ROM.read_bytes())
    import tactics
    tactics.apply(image, insert.encode)
    import packed_labels
    packed_labels.apply(image, insert.encode)
    insert.fix_checksum(image)
    out.write_bytes(bytes(image))

    print(f"== built {out.relative_to(ROOT)} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
