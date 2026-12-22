"""quiz_answers.py: the typed answers, their prompts and their length limits.

Some requests make the player type a word on the name-entry screen. Bank 3 holds a pointer table at 0xC001 (21 default
strings or answers, then their 21 prompts) and bank 2 a limit per entry at 0x802B (letters + 1). The game compares the
typed text with the stored one byte for byte, so an answer has to be exactly what the dialogue teaches. Clipped into
their Japanese slots they were not (JUGG, FRANCI, HM?). This step writes them to bank 3's zero tail, re-points the
table and raises the limits. The dialogue side is script/vwf_review_text.py, "typed answers".

    python -X utf8 tools/quiz_answers.py            # patch build/topnd_en.gbc
    python -X utf8 tools/quiz_answers.py --check    # validate only
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import insert  # noqa: E402

BUILD = ROOT / "build" / "topnd_en.gbc"
TABLE, PROMPTS, LIMITS = 0xC001, 21, 0x802B
POOL = (0xFF20, 0x10000)
MAX_LETTERS, PROMPT_CELLS = 14, 18

# entry -> (answer, prompt or None to keep the existing one)
ANSWERS = {
    8: ("FRANCINE", None),
    11: ("JUGGLER", None),
    12: ("PARENTLESS", "?????????? SPARROW"),
    13: ("DUNNO", "NEXT LINE? ?????"),
    14: ("DEATH", "...AM I ?????"),
    15: ("I SEE", "? ???..."),
    16: ("NO IDEA", "?? ????."),
    17: ("I WILL RETURN", "? ???? ??????."),
    18: ("SURE WE WILL", "???? ?? ????..."),
    19: ("NEVER SAY THAT", "????? ??? ????!"),
}


def blank(answer):
    return "".join("?" if ch != " " else " " for ch in answer)


def plan():
    """[(file offset, bytes)]"""
    writes, at = [], POOL[0]
    for entry, (answer, prompt) in ANSWERS.items():
        if len(answer) > MAX_LETTERS:
            raise ValueError(f"{answer!r} is longer than the entry field")
        writes.append((LIMITS + entry, bytes([len(answer) + 1])))
        texts = [(entry, answer)]
        if prompt is not None:
            if len(prompt) > PROMPT_CELLS or blank(answer) not in prompt:
                raise ValueError(f"prompt {prompt!r} does not show the shape of {answer!r}")
            texts.append((entry + PROMPTS, prompt))
        for slot, text in texts:
            raw = insert.encode(text) + b"\0"
            if at + len(raw) > POOL[1]:
                raise ValueError("bank 3's tail is full")
            writes += [(at, raw), (TABLE + 2 * slot, (at - 0xC000 + 0x4000).to_bytes(2, "little"))]
            at += len(raw)
    return writes


def apply(image):
    if any(image[POOL[0]:POOL[1]]):
        raise ValueError("bank 3's tail is in use")
    for at, data in plan():
        image[at:at + len(data)] = data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    count = len(plan())
    if not args.check:
        image = bytearray(BUILD.read_bytes())
        apply(image)
        BUILD.write_bytes(bytes(image))
    print(f"typed answers: {len(ANSWERS)} answers, {count} writes {'planned' if args.check else 'applied'}")


if __name__ == "__main__":
    main()
