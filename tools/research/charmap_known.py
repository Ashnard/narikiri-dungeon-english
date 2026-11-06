"""charmap_known.py: the code -> glyph facts that are VERIFIED, and nothing else.

Every entry here was read from a running frame or from ROM bytes whose rendering was read on a frame. Anything not
listed is unknown; `decode()` prints it as <XX> so a wrong assumption cannot hide.

VERIFIED
  ASCII 0x20..0x7E  identity. Literal runs "NAMCO" (0x32B4C), "BGM01" (0x98075), "START" (0x7B1F3) are stored as
                    ASCII and drawn as Latin letters. tools/research/ascii_verify.py
  0x00              terminator (start-menu string at 0x0B630 is 11 bytes for 11 drawn glyphs)
  0x0D              line break (menu strings drawn on two lines)
  0x01, 0x02, 0x05  、 。 ・ (song-title rows: "BGM01  2.BGM02、" draws the 、 where 0x01 sits)
  0xE3, 0xE4        子 供  (prologue page 1 line 1; glyph art in tools/research/glyph_map.py)
  ellipsis          drawn as three dots across three cells; whether it is one code or three is OPEN

OPEN
  the hiragana block (its codes and its order) - the single blocker. See docs/re/text.md.
"""

ASCII = {b: chr(b) for b in range(0x20, 0x7F)}
PUNCT = {0x01: "\u3001", 0x02: "\u3002", 0x05: "\u30fb"}
KANJI = {0xE3: "\u5b50", 0xE4: "\u4f9b"}
KNOWN = {**ASCII, **PUNCT, **KANJI}
TEXT = {0x00: "<END>", 0x0D: "\n"}


def decode(data, start=0, limit=None, unknown="<{b:02X}>"):
    out = []
    end = len(data) if limit is None else start + limit
    for b in data[start:end]:
        if b == 0x00:
            break
        if b in TEXT:
            out.append(TEXT[b])
        elif b in KNOWN:
            out.append(KNOWN[b])
        else:
            out.append(unknown.format(b=b))
    return "".join(out)


if __name__ == "__main__":
    from pathlib import Path
    rom = Path(__file__).resolve().parents[2] / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
    data = rom.read_bytes()
    print("verified codes:", len(KNOWN), f"({len(ASCII)} ascii + {len(PUNCT)} punct + {len(KANJI)} kanji)")
    print("song row  :", repr(decode(data, 0x98075, 40)))
    print("credit row:", repr(decode(data, 0x32B3F, 40)))
    print("menu      :", repr(decode(data, 0x0B630, 12)))
