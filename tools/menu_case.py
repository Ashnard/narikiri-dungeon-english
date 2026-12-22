"""menu_case.py: put the printed menu strings in upper and lower case (D57), in the places listed in script/menu_casing.py.

Works on the finished ROM, letter by letter: no string changes its length, and no control code is touched.

    python -X utf8 tools/menu_case.py            # print every converted string, to read it through
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "script"), str(ROOT / "tools")]

import casing  # noqa: E402
import dialogue_case  # noqa: E402
import insert  # noqa: E402
import menu_casing  # noqa: E402

CONTROL_LENGTH = {3: 2, 4: 2, 5: 3, 6: 3}
HOME_BANNER = 0x9C550                     # "{03D9}{04C005}": the name the player gave the house, shown on entering it
QUOTES = {0x27, 0xA2, 0xA3, 0xA5}         # 27 is the heart
SMALL_WORDS = {"A", "AND", "FOR", "FROM", "IN", "OF", "THE", "TO"}
WORD = re.compile(r"\{[^}]*\}|[A-Z]+")


def decode(raw):
    """The string with control codes in braces, or None if it is not English."""
    out, i = [], 0
    while i < len(raw):
        code = raw[i]
        if code in CONTROL_LENGTH:
            size = CONTROL_LENGTH[code]
            if code == 4 and raw[i + 1:i + 2] in (b"\xC0", b"\xE8"):
                size = 3
            if i + size > len(raw):
                return None
            out.append("{" + raw[i:i + size].hex().upper() + "}")
            i += size
            continue
        if code == 0xA1:
            out.append(".")
        elif 0x20 <= code < 0x60 and code not in QUOTES:
            out.append("," if code == 0x2E else chr(code))
        elif code == 1 or code == 0x7E or code in QUOTES:
            out.append("{%02X}" % code)
        elif code == 2:
            out.append("|")
        else:
            return None
        i += 1
    text = "".join(out)
    return text if re.search("[A-Z]", re.sub(r"\{[^}]*\}", "", text)) else None


def title(text):
    first = True

    def word(match):
        nonlocal first
        token = match.group()
        if token[0] == "{":
            first = token in ("{01}", "{7E}")
            return token
        leads, first = first or text[max(0, match.start() - 1):match.start()] in ("", ":", "("), False
        after_name = text[:match.start()].endswith("}") and not leads
        if token in menu_casing.FIXED and token != "MAX":
            return menu_casing.FIXED[token]
        if after_name or (token in SMALL_WORDS and not leads and len(token) > 1):
            return token.lower()
        return token[0] + token[1:].lower()
    return WORD.sub(word, text)


def sentence(text, continued=False, names=frozenset()):
    """dialogue_case's rules, with the words that only menus use."""
    keep_fixed, keep_names = casing.FIXED, casing.NAMES
    casing.FIXED, casing.NAMES = keep_fixed | menu_casing.FIXED, keep_names | menu_casing.NAMES | names
    try:
        prefix = re.match(r"[012] (?=[A-Z])| +", text)      # a leading space means "goes on" only in the dialogue
        head = prefix.group() if prefix else ""
        body = text[len(head):]
        return head + (dialogue_case.convert(" " + body)[1:] if continued else dialogue_case.convert(body))
    finally:
        casing.FIXED, casing.NAMES = keep_fixed, keep_names


def strings(rom):
    """Yields (address, text, converted) for everything script/menu_casing.py lists."""
    table, count = menu_casing.QUIZ
    bank = table // 0x4000 * 0x4000 - 0x4000
    quiz = [bank + int.from_bytes(rom[table + 2 * i:table + 2 * i + 2], "little") for i in range(2 * count)]
    typed = set(quiz[:count])
    for at in sorted(set(quiz[count:])):
        text = decode(rom[at:rom.index(0, at)])
        if text:
            yield at, text, sentence(text)
    for start, end, style in menu_casing.RANGES:
        at = start
        while at < end:
            stop = rom.index(0, at)
            text = decode(rom[at:stop])
            if text and at not in typed:
                yield at, text, title(text) if style == "title" else sentence(text, at in menu_casing.CONTINUED)
            at = stop + 1
    table, count = menu_casing.QUESTS
    bank = table // 0x4000 * 0x4000 - 0x4000
    for page in range(count):
        lines = []
        for i in range(8):
            at = table + page * 16 + i * 2
            at = bank + int.from_bytes(rom[at:at + 2], "little")
            lines.append((at, decode(rom[at:rom.index(0, at)]) or ""))
        for group in (lines[:3], lines[3:6]):
            done = sentence("|".join(text for _at, text in group), names=menu_casing.QUEST_NAMES).split("|")
            yield from ((at, text, new) for (at, text), new in zip(group, done) if text)
        for (at, text), style in zip(lines[6:], (title, lambda text: sentence(text, names=menu_casing.QUEST_NAMES))):
            if text:
                yield at, text, style(text)


def converted(rom):
    """{address: (text, converted)}, each address once."""
    out = {}
    for at, text, new in strings(rom):
        for old, wanted in menu_casing.FIXES.get(at, ()):
            if old not in new:
                raise ValueError(f"menu casing fix {at:06X}: {old!r} is not in {new!r}")
            new = new.replace(old, wanted)
        if new.upper() != text.upper() or len(new) != len(text):
            raise ValueError(f"menu casing changes the wording at {at:06X}: {new!r}")
        if out.setdefault(at, (text, new)) != (text, new):
            raise ValueError(f"{at:06X} is cased in two ways: {out[at][1]!r}, {new!r}")
    missing = (menu_casing.CONTINUED | set(menu_casing.FIXES)) - set(out)
    if missing:
        raise ValueError(f"menu casing names strings that do not exist: {', '.join(f'{at:06X}' for at in sorted(missing))}")
    return out


def apply(rom):
    """Write the small letters. Returns the number of strings and letters changed."""
    letters = 0
    table = converted(rom)
    for at, (_text, new) in table.items():
        i = at
        for part in re.findall(r"\{[^}]*\}|.", new):
            if part[0] == "{":
                i += len(part) // 2 - 1
                continue
            if part.islower():
                if rom[i] not in (ord(part.upper()), insert.DIALOGUE[part]):
                    raise ValueError(f"menu casing lost its place at {i:06X}")
                rom[i] = insert.DIALOGUE[part]
                letters += 1
            i += 1
    return {"strings": len(table), "small_letters": letters}


def token_length(rom, at):
    if rom[at] == 4 and rom[at + 1] in (0xC0, 0xE8):
        return 3
    return CONTROL_LENGTH.get(rom[at], 1)


def mark(rom, marker_base):
    """Tell the dialogue renderer to draw these strings in the small font; it asks for every character.

    It prints some of them, such as the place names, and without the mark it would use the original font, where a-z are
    kana. The menu printer does not look at the marks, so all strings get them.
    """
    for at in (*converted(rom), HOME_BANNER):
        while rom[at]:
            if rom[at] >= 0x20 or rom[at] in CONTROL_LENGTH:
                rom[marker_base + (at >> 3)] |= 1 << (at & 7)
            at += token_length(rom, at)


def main():
    rom = bytearray((ROOT / "build" / "topnd_en.gbc").read_bytes())
    for at, (_text, new) in converted(rom).items():
        print(f"{at:06X} {new}")


if __name__ == "__main__":
    main()
