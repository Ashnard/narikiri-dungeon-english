"""gen_tbl.py: write tbl/narikiri.tbl from the verified charmap.

The .tbl is generated, never hand-edited: `tools/research/charmap_solved.py` is the single source of truth, and this
script refuses to write a table that fails the self-test against the game's own strings. Unknown codes are simply
absent from the file, so an extractor that hits one reports it instead of emitting a wrong character.

    python -X utf8 tools/research/gen_tbl.py
"""
from pathlib import Path

import charmap_solved as cs

ROOT = Path(__file__).resolve().parents[2]
TBL = ROOT / "tbl" / "narikiri.tbl"


def main():
    data = cs.nd.ROM.read_bytes() if hasattr(cs, "nd") else (ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc").read_bytes()
    bad = cs.selftest(data)
    if bad:
        raise SystemExit(f"refusing to write a table that fails self-test: {bad[:3]}")

    lines = ["# Tales of Phantasia: Narikiri Dungeon (GBC) - generated, do not edit",
             "# Source: tools/research/charmap_solved.py  (method in docs/re/text.md)",
             "# Unknown codes are absent on purpose: report them, do not guess.",
             ]
    for code in sorted(cs.CMAP):
        ch = cs.CMAP[code]
        if code == 0x00:
            continue
        if code == 0x0D:
            lines.append("0D=<LINE>")
        elif code == 0x20:
            lines.append("20= ")
        else:
            lines.append(f"{code:02X}={ch}")
    TBL.parent.mkdir(parents=True, exist_ok=True)
    TBL.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {TBL.relative_to(ROOT)} with {len(lines) - 3} codes")
    print("unknown codes:", 256 - len(cs.CMAP))


if __name__ == "__main__":
    main()
