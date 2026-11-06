"""review_dump.py: readable dump of the review_text flags, for a human read-through.

Prints each flagged translation with its Japanese, its English and which concept word went missing, so the list can be
worked top to bottom instead of being pattern-matched.

    python -X utf8 tools/research/review_dump.py > work/review.txt
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402
import nd  # noqa: E402
from review_text import CONCEPTS  # noqa: E402


def main():
    data = nd.ROM.read_bytes()
    n = 0
    for _, _, addr, _, en in ins.load_translations():
        end = data.find(b"\x00", addr)
        jp = cs.decode(data, addr, end - addr + 1)
        missing = [ch for ch in CONCEPTS
                   if ch in jp and not any(w in en.upper() for w in CONCEPTS[ch])]
        if not missing:
            continue
        n += 1
        print(f"{n:3d} {addr:06X} slot={end - addr:3d} lost={''.join(missing)}")
        print(f"    JP {jp}")
        print(f"    EN {en}")
    print(f"\n{n} flagged")


if __name__ == "__main__":
    main()
