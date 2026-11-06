"""make_ken_batch.py: build a batch of strings where 剣士 (swordsman) was rendered as a weapon.

剣士 is a PERSON - a swordsman. Until 0x3B was identified as 剣 the source was unreadable, and the class table came out
describing weapons: "BEGINNER SWORD", "REAL SWORD", "SKILLED SWORD". This collects every translated string whose
Japanese contains 剣士 but whose English says SWORD or WARRIOR, in wrap_batch's column layout so wrap_apply can validate
the result.

    python -X utf8 tools/research/make_ken_batch.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402
import nd  # noqa: E402

HEADER = ["ADDR", "SLOT", "PAGES", "USED", "SPARE", "CURRENT_EN", "JAPANESE"]


def main():
    data = nd.ROM.read_bytes()
    rows = ["\t".join(HEADER)]
    for _name, _lineno, addr, _slot, en in ins.load_translations():
        end = data.find(b"\x00", addr)
        stop = end if end > addr else addr + 60
        jp = cs.decode(data, addr, min(60, stop - addr))
        if "剣士" not in jp or "SWORDSMAN" in en:
            continue
        if not any(w in en for w in ("SWORD", "WARRIOR")):
            continue
        slot = stop - addr
        used = len(ins.encode(en))
        rows.append(
            "\t".join([f"{addr:06X}", str(slot), str(en.count("|") + 1), str(used),
                       str(slot - used), en.replace("\t", " "), jp])
        )
    out = ROOT / "work" / "tl" / "ken.tsv"
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}: {len(rows) - 1} row(s)")


if __name__ == "__main__":
    main()
