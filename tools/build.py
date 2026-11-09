"""build.py: assemble build/topnd_en.gbc from the Japan dump plus script/translations.txt.

Checks the dump against rom.sha1 first, then applies every translation with tools/insert.py's rules (verified
character set, byte-count fit, ROM/script agreement), applies the code patches below, sets the cartridge title and
rewrites both cartridge checksums.

    python -X utf8 tools/build.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable

# The cartridge title field is 16 bytes at 0x134. The Japan dump reads `TOPNARIKIRIAN6J`; the English release says what
# it is, in capitals because that is all the field can hold. Anything shorter is padded with 0x00.
ROM_TITLE = b"NARIKIRI DUNGEON"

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


def apply_code_patches(image):
    for offset, old, new, why in CODE_PATCHES:
        got = image[offset]
        if got != old:
            raise SystemExit(f"code patch at {offset:#08x} expected {old:#04x}, found {got:#04x} ({why})")
        image[offset] = new
    print(f"== applied {len(CODE_PATCHES)} code patch(es)")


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
    print("== translating the battle vocabulary")
    run("name_patch.py")
    print("== translating the map screen's place names")
    run("repoint.py", "--apply")
    print("== redrawing the title's subtitle box")
    run("title_art.py", "--apply")
    print("== padding the costume-form descriptions")
    run("form_descriptions.py")
    out = ROOT / "build" / "topnd_en.gbc"
    if not out.is_file():
        raise SystemExit("build produced no output")

    image = bytearray(out.read_bytes())
    apply_code_patches(image)
    # The cartridge title: 16 bytes at 0x134, zero padded. Setting it here keeps it inside the checksum recomputation
    # below - the field is covered by the header checksum, so writing it after that would ship a stale one.
    image[0x134:0x144] = ROM_TITLE.ljust(16, b"\x00")[:16]
    # insert.py fixes the header checksum for the text; the menu and code patches above change bytes after that, so the
    # checksum has to be recomputed last or the build ships with a stale one.
    sys.path.insert(0, str(ROOT / "tools"))
    import insert
    insert.fix_checksum(image)
    out.write_bytes(bytes(image))

    print(f"== built {out.relative_to(ROOT)} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
