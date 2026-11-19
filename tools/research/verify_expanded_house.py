"""Check expanded house passages from checkpoints made by a fresh cold run."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/research")]
import nd
import insert
import vwf_rom_harness as h
from progress_vwf_saved_pages import border_cells

CASES = {
    "story_intro": ["NOW THEN...", "THESE TWO CHILDREN AND THEIR PET", "WILL SET OUT ON AN ADVENTURE.",
                    "THE TRUTH ABOUT KLUA IS...", "NO, NOT YET.", "ALL WILL BECOME CLEAR IN TIME,",
                    "AS DIOA AND MELA GROW UP."],
    "house_books": ["YOU CAN READ MANY GUIDES IN THIS HOUSE.", "STAND IN FRONT OF A BOOKSHELF",
                    "AND PRESS THE A BUTTON."],
    "house_book_example": ["FOR EXAMPLE, THIS BOOK", "EXPLAINS THE NARIKIRI JOB."],
    "house_rooms": ["MY HOME HAS FOUR ROOMS.", "THE ROOM ON THE LEFT IS FOR DIOA.",
                    "THE ONE ON THE RIGHT IS FOR MELA.", "MARTEL HAS THE ROOM UPSTAIRS.",
                    "PLEASE GO AND SEE IT.", "GO DOWN TO LEAVE THE HOUSE."],
    "house_save": ["REMEMBER THIS SYMBOL.", "IT IS A MEMORY STONE.", "STAND ON IT TO SAVE YOUR GAME.",
                   "THE SUSPEND SAVE IN THE MENU", "IS ERASED WHEN YOU RESUME.",
                   "TO KEEP YOUR SAVE DATA,", "SAVE HERE AT THE MEMORY STONE."],
    "forgotten_question": ["OH! I FORGOT SOMETHING IMPORTANT."],
    "ask_name": ["NEXT, PLEASE TELL ME YOUR NAME."],
    "ask_title": ["ONE LAST QUESTION:", "WHAT WOULD YOU LIKE DIOA", "AND THE OTHERS TO CALL YOU?"],
    "address_options": ["1: CALL ME PARNT.", "2: CALL ME FAMILY."],
    "grand_title": ["3: GIVE ME A GRAND TITLE."],
    "change_title": ["IF YOU CHANGE YOUR MIND,", "YOU CAN CHANGE THAT LATER."],
    "frog_figurine": ["JUST TALK TO THIS FROG FIGURINE", "TO CHANGE IT."],
    "dash_map": ["ONE MORE TIP, JUST FOR YOU.", "HOLD THE A BUTTON WHILE MOVING",
                 "TO DASH WHEN YOU ARE IN A HURRY.", "PRESS START TO SEE A MAP", "OF YOUR CURRENT LOCATION."],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=ROOT / "work/vwf/naming_candidate.gbc")
    parser.add_argument("--tag", default="naming_candidate")
    parser.add_argument("--delay", type=int, default=12,
                        help="frames to wait after each input, to vary interrupt timing")
    parser.add_argument("--player-name", help="seed an alternate player name at the address-choice checkpoint")
    args = parser.parse_args()
    out = ROOT / "work/vwf"
    rom_bytes = args.rom.read_bytes()
    checks = []
    bad_fetches = []
    for name, pages in CASES.items():
        pb = nd.new_emulator(args.rom)
        def check_fetch(_):
            bank = int(pb.memory[0xC706])
            ptr = int(pb.memory[0xC707]) | int(pb.memory[0xC708]) << 8
            if 0 < bank < len(rom_bytes) // 0x4000 and 0x4000 <= ptr < 0x8000:
                expected = rom_bytes[bank * 0x4000 + ptr - 0x4000]
                if pb.register_file.A != expected:
                    bad_fetches.append({"case": name, "bank": bank, "pointer": f"{ptr:04X}",
                                        "expected": expected, "actual": int(pb.register_file.A)})
        pb.hook_register(0, 0x164A, check_fetch, None)
        try:
            with (out / f"cold_story_{args.tag}" / f"{name}_entry.state").open("rb") as stream:
                pb.load_state(stream)
            if name == "address_options" and args.player_name:
                encoded = insert.encode(args.player_name)
                if len(encoded) > 8 or b"\0" in encoded:
                    parser.error("player name must fit the eight-character buffer")
                pb.memory[0xC982:0xC98B] = (encoded + b"\0").ljust(9, b"\0")
                pages = [f"1: CALL ME {args.player_name}.", pages[1]]
            baseline = None
            for index, text in enumerate(pages):
                for _ in range(3600):
                    pb.tick(1, False)
                    if pb.memory[0xFFD4] == 8:
                        break
                else:
                    raise RuntimeError(f"{name} page {index + 1} did not open")
                pb.tick(30, True)
                pb.memory[0xFF4F] = 0
                actual = bytes(pb.memory[0x8E00:0x8F00]) + bytes(pb.memory[0x8F10:0x9000])
                frame = border_cells(pb, int(pb.memory[0xFF42]) >= 64)
                f0 = bytes(pb.memory[0x8F00:0x8F10])
                if baseline is None:
                    baseline = (frame, f0)
                frame_ok = (all(v == baseline[0][i] for i, v in enumerate(frame) if i != 38)
                            and f0 == baseline[1])
                checks.append({"case": name, "page": index + 1, "expected": text,
                               "source_bank": pb.memory[0xC706],
                               "golden_ok": actual == b"".join(h.golden_tiles(text)[:31]),
                               "frame_ok": frame_ok})
                pb.screen.image.save(out / f"house_expanded_{name}_{index + 1:02}.png")
                if index + 1 < len(pages):
                    nd.press(pb, "a", wait=args.delay)
        finally:
            pb.stop(save=False)
    report = {"rom_sha1": hashlib.sha1(rom_bytes).hexdigest(), "delay": args.delay,
              "seeded_player_name": args.player_name,
              "checks": checks, "bad_fetches": bad_fetches}
    suffix = "_name" if args.player_name else ""
    (out / f"house_expanded_check_{args.delay}{suffix}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    failures = [c for c in checks if not c["golden_ok"] or not c["frame_ok"] or c["source_bank"] != 0x91]
    print(json.dumps({"rom_sha1": report["rom_sha1"], "pages": len(checks), "failures": failures,
                      "bad_fetches": bad_fetches}, indent=2))
    return int(bool(failures or bad_fetches))


if __name__ == "__main__":
    raise SystemExit(main())
