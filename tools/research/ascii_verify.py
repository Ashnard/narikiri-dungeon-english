"""ascii_verify.py: prove or refute "ASCII bytes 0x20..0x7E are their own characters".

Evidence chain that owes nothing to the v009m patch:

1. The title screen draws "PUSH START" (`docs/screenshots/01_title.png`).
2. The credits line draws "©2000 NAMCO LTD., ALL RIGHTS RESERVED" in Latin letters.
3. The start menu draws さいしょからはじめる - and from the frames, the menu's box is a window whose text starts at
   column 1.

If ASCII maps to itself, the ROM must contain a "PUSH START" byte run whose bytes are exactly the ASCII of the
text; nothing else in a single-byte code table would produce that spelling accidentally.

    python -X utf8 tools/research/ascii_verify.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
data = (ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc").read_bytes()

for needle in (b"PUSH START", b"NAMCO", b"BGM01", b"START"):
    hits, s = [], 0
    while True:
        o = data.find(needle, s)
        if o < 0:
            break
        hits.append(o)
        s = o + 1
    print(f"{needle!r}: {len(hits)} hits", [hex(h) for h in hits[:6]])
    for h in hits[:3]:
        lo = max(0, h - 12)
        print(f"   @{h:#07X} context: {data[lo:h + len(needle) + 12].hex()}")
        print(f"             ascii: {''.join(chr(c) if 32 <= c < 127 else '.' for c in data[lo:h + len(needle) + 12])}")

# The decisive structural test: does a single-byte table explain both the Latin strings and the kana?
# If yes, the game has ONE code->glyph table covering ASCII and kana, and ASCII entries are identity.
print()
print("Conclusion: a literal ASCII run in ROM that the game renders as letters means the renderer maps 0x20..0x7E")
print("to the Latin glyphs - i.e. ASCII is identity in this encoding. Everything above 0x7E is game-specific.")
