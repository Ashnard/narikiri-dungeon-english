"""font_bank_test.py: can the glyph source bank be repointed, and can the ROM grow?

The display-list executor at bank 0 `0x15F8` hard-codes its source bank:

    15F8  3E 2A      LD A,2A        <- the only thing that pins the font to bank 0x2A
    15FA  EA 00 21   LD (2100),A    <- MBC5 ROM bank select (low 8 bits)
    15FD  2A 5F / 2A 57 / 2A 4F / 2A E5 67 69   <- dest, then src hi/lo, then bytes out

A one-byte patch at `0x15F9` redirects every record it copies. Two scenarios are compared against the
unpatched build, so a repointed font is proven where it is actually used (dialogue and menus are the
same executor):

  prologue  boot -> new game -> pages 1-3: the box's tile run per page
  boss      the player's own save (build/topnd_en_beta25.sav), loaded through CONTINUE, then the route
            that reaches the Sylph battle: 3 tiles up, right until the teleport, A to clear the
            FINAL FLOOR banner, 4 up, then three A presses through the cutscene into the battle

The oracle is the screen (a byte-exact frame hash) plus the dialogue tile runs. Controls:

  grow   4 MB ROM, header 0x07, nothing else            (does the ROM size change anything?)
  dup    bank 0x80 = full copy of 0x2A, executor ->0x80  (does the repoint change anything?)
  part   bank 0x80 = only the 8 KB the hook saw read     (can the font live in a fresh bank?)
  blank  part, but the sheet zeroed inside 0x80          (control: the reads must come from 0x80)

    python -X utf8 tools/research/font_bank_test.py
"""
from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))
import nd  # noqa: E402

BASE_ROM = ROOT / "build" / "topnd_en.gbc"
SAVE = ROOT / "build" / "topnd_en_beta25.sav"      # the player's save, before the boss room
OUT = ROOT / "work" / "vwf"
BANK2A, NEW_BANK = 0x2A, 0x80
PATCH_AT = 0x15F9          # the immediate of `LD A,2A`
HOOK = 0x1607              # here HL holds the record's source address
SHEET_LO, SHEET_HI = 0x190B, 0x290B


def build_variant(name: str, *, grow: bool = True, copy_bank: bool = False,
                  region: tuple[int, int] | None = None, patch: bool = True,
                  blank_region: bool = False) -> Path:
    rom = bytearray(BASE_ROM.read_bytes())
    assert len(rom) == 0x200000, f"expected a 2 MB ROM, got {len(rom):#x}"
    if grow:
        rom += b"\x00" * (0x400000 - len(rom))          # 4 MB = 256 banks
        rom[0x148] = 0x07
    dst, src = NEW_BANK * 0x4000, BANK2A * 0x4000
    if copy_bank:
        rom[dst:dst + 0x4000] = rom[src:src + 0x4000]
    elif region:
        lo, hi = region
        rom[dst + lo:dst + hi] = rom[src + lo:src + hi]
    if blank_region:
        rom[dst + SHEET_LO:dst + SHEET_HI] = b"\x00" * (SHEET_HI - SHEET_LO)
    if patch:
        rom[PATCH_AT] = NEW_BANK
    chk = 0
    for i in range(0x134, 0x14D):
        chk = (chk - rom[i] - 1) & 0xFF
    rom[0x14D] = chk                                    # header checksum over 0x134-0x14C
    path = OUT / name
    path.write_bytes(bytes(rom))
    for stale in OUT.glob(f"{path.stem}.*"):            # never inherit a battery save
        if stale.suffix in (".sav", ".srm"):
            stale.unlink()
    return path


def with_save(rom: Path) -> None:
    """PyBoy's battery-RAM file is `<rom>.gbc.ram` - a `.sav` beside the ROM is ignored."""
    shutil.copyfile(SAVE, rom.with_suffix(".gbc.ram"))


def without_save(rom: Path) -> None:
    ram = rom.with_suffix(".gbc.ram")
    if ram.exists():
        ram.unlink()


def tap(pb, key, hold=6, settle=30):
    pb.button_press(key.upper())
    for _ in range(hold):
        pb.tick(1, True)
    pb.button_release(key.upper())
    for _ in range(settle):
        pb.tick(1, True)


def held(pb, key, frames, settle=18):
    pb.button_press(key.upper())
    for _ in range(frames):
        pb.tick(1, True)
    pb.button_release(key.upper())
    for _ in range(settle):
        pb.tick(1, True)


def frame(pb) -> str:
    return hashlib.sha1(pb.screen.image.tobytes()).hexdigest()[:12]


def tile_run(pb) -> tuple:
    return tuple(pb.tilemap_background[c, r] for r in (14, 16) for c in range(2, 14))


def open_rom(rom: Path):
    pb = nd.new_emulator(rom)
    return pb


def scenario_prologue(rom: Path) -> dict:
    without_save(rom)                  # a save beside the ROM would load CONTINUE instead of NEW GAME
    pb = open_rom(rom)
    nd.open_prologue(pb)
    runs = {}
    for page in (1, 2, 3):
        nd.prologue_page(pb, page)
        runs[page] = tile_run(pb)
    out = {"runs": runs, "frames": frame(pb)}
    pb.stop(save=False)
    return out


def scenario_boss(rom: Path) -> dict:
    """Load the player's save and walk the route to the Sylph battle."""
    with_save(rom)
    pb = open_rom(rom)
    nd.boot(pb)
    tap(pb, "start")
    for _ in range(200):
        pb.tick(1, True)
    tap(pb, "a")                       # CONTINUE
    for _ in range(120):
        pb.tick(1, True)
    tap(pb, "a")                       # LOAD DATA? -> Y
    for _ in range(200):
        pb.tick(1, True)
    for _ in range(3):                 # clear the prep-room message
        tap(pb, "a")

    for _ in range(3):                 # 3 tiles up
        tap(pb, "up")

    prev = pb.screen.image.tobytes()
    for _ in range(40):                # right until the teleport
        held(pb, "right", 18)
        cur = pb.screen.image.tobytes()
        if sum(1 for a, b in zip(prev, cur) if a != b) > 2000:
            break
        prev = cur
    for _ in range(60):
        pb.tick(1, True)

    tap(pb, "a", settle=90)            # clears the FINAL FLOOR banner
    for _ in range(4):                 # walk up to the trigger
        held(pb, "up", 24)

    lines, seen = [], {frame(pb)}
    for _ in range(6):                 # the cutscene, then the battle
        tap(pb, "a", settle=90)
        lines.append(tile_run(pb))
        seen.add(frame(pb))
    out = {"lines": lines, "frames": sorted(seen), "battle": frame(pb)}
    pb.stop(save=False)
    return out


def compare(a: dict, b: dict) -> list[str]:
    bad = []
    for key in a:
        if key in ("runs", "lines"):
            if a[key] != b[key]:
                bad.append(key)
        elif a[key] != b[key]:
            bad.append(key)
    return bad


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    if not SAVE.exists():
        print(f"missing {SAVE} - the boss scenario needs the player's save")
        return 2

    plain = build_variant("rom_baseline.gbc", grow=False, patch=False)
    print("baseline ...")
    base_pro, base_boss = scenario_prologue(plain), scenario_boss(plain)

    print("baseline repeat (determinism) ...")
    pro2, boss2 = scenario_prologue(plain), scenario_boss(plain)
    noise = compare(base_pro, pro2) + compare(base_boss, boss2)
    print("  " + ("deterministic" if not noise else f"NOT deterministic: {noise}"))

    variants = [
        ("grow", dict(grow=True, patch=False)),
        ("dup", dict(grow=True, copy_bank=True)),
        ("part", dict(grow=True, region=(0x1000, 0x3000))),
        ("blank", dict(grow=True, region=(0x1000, 0x3000), blank_region=True)),
    ]
    results = []
    for name, kwargs in variants:
        rom = build_variant(f"rom_{name}.gbc", **kwargs)
        pro, boss = scenario_prologue(rom), scenario_boss(rom)
        bad = compare(base_pro, pro) + compare(base_boss, boss)
        results.append((name, bad))
        print(f"{name:6} -> " + ("identical" if not bad else f"DIFFERS in {bad}"))

    print("\nblank is the control: if it *matches*, the repoint is a no-op and nothing above proves anything.")
    expected_blank = compare(base_pro, scenario_prologue(OUT / "rom_blank.gbc"))
    print(f"  control differs as it must: {'yes' if expected_blank else 'NO - test invalid'}")

    ok = all(not bad for name, bad in results if name != "blank") and expected_blank
    print("\nRESULT:", "repoint + 4 MB growth verified" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
