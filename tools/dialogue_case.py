"""dialogue_case.py: turn the capitals of the dialogue script into upper and lower case (D56).

Only text drawn by the variable-width renderer may use lower case: codes 0x60-0x7A are Japanese in the original font.
The rules give each sentence a capital; script/casing.py holds the names and the exceptions. Case never changes a line's
length. An apostrophe does, so lines that gain one are moved to a dialogue bank (redirected()).

    python -X utf8 tools/dialogue_case.py            # print every converted line, to read it through
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "script"), str(ROOT / "tools")]

import casing  # noqa: E402
from dialogue_stream import token_width, tokens  # noqa: E402

JAPANESE = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"

STORY_BANKS = range(0x19, 0x2B)     # dialogue only; the lower banks hold menu text drawn with the original font
TOKEN = re.compile(r"\{[0-9A-Fa-f ]+\}|[A-Za-z']+|\.\.+|.", re.S)
BANK_ID = re.compile(r"\{[12][0-9A-F]\}")
GAPS = (" ", "|", "{01}")


def is_word(token):
    return token[0].isalpha() or token[0] == "'"


def titled_words(tokens, text):
    """Indexes of the words that are part of a name made of several words."""
    words = [(i, t) for i, t in enumerate(tokens) if is_word(t)]
    marked = set()
    for phrase in casing.PHRASES:
        want = phrase.split()
        for at in range(len(words) - len(want) + 1):
            run = words[at:at + len(want)]
            if [w for _, w in run] == want and all(
                    is_word(t) or t in GAPS for t in tokens[run[0][0]:run[-1][0]]):
                marked.update(i for i, w in run if w not in casing.SMALL)
    if "RECIPE" in text:                    # recipe scrolls name costumes: "A RECIPE FOR X:|Y + Z."
        for i, t in enumerate(tokens):
            for step in {"+": (-1, 1), ":": (-1,)}.get(t, ()):
                j = i + step
                while 0 <= j < len(tokens) and (tokens[j] == " " or is_word(tokens[j])) and tokens[j] != "FOR":
                    if is_word(tokens[j]):
                        marked.add(j)
                    j += step
    return marked


def convert(text, address=None):
    """The line in upper and lower case. Lines written in mixed case stay as they are."""
    bare = re.sub(r"\{[^}]*\}", "", text)
    if bare != bare.upper():
        return text
    tokens = TOKEN.findall(text)
    titled = titled_words(tokens, text)
    out = []
    # start: the next word opens a sentence. ended: it would if a new page came first.
    # A line that opens with a space goes on after an item name drawn just before it.
    start = ended = not text.startswith(" ")
    before, previous, owner = "", "", ""
    kin_named = None                        # how the last family word was written, for "mom and dad"
    for i, t in enumerate(tokens):
        if is_word(t):
            kin = t in casing.KIN
            if kin:
                if owner != "AND" or kin_named is None:
                    kin_named = owner not in casing.OWNERS
            elif t != "AND":
                kin_named = None
            if t in casing.FIXED:
                word = casing.FIXED[t]
            elif len(t) == 1 and t not in "AI":
                word = t.lower() if re.match(r"\{0[456]", previous) else t      # the plural s after an inserted name
            elif t == "I" or start or t in casing.NAMES or i in titled or (kin and kin_named):
                word = t[0] + t[1:].lower()
            else:
                word = t.lower()
            out.append(word)
            owner = t
            start = ended = False
        else:
            if t in ".!?:>":
                start = ended = True
            elif t.startswith("..") or t == ")":
                ended = True                # "WAIT... WHAT" goes on in lower case, but a new page starts afresh
            elif t == "|":
                start = start or ended
            elif t == "," and previous.isdigit() and not before.isdigit():
                start = True                # numbered choices: "1,ORDER 2,EXPLAIN"
            elif t.startswith("{"):
                if not (t == "{01}" or t.startswith("{03") or t == "{05C6CA}" or (i == 0 and BANK_ID.fullmatch(t))):
                    start = ended = False
                    owner, kin_named = "", None
            elif t.isdigit():
                start = ended = False
            out.append(t)
        before, previous = previous, t
    result = "".join(out)
    for old, new in casing.FIXES.get(address, ()):
        # The scripts pad with extra spaces; a space in a fix stands for any run of them, which is kept.
        words = "( +)".join(re.escape(part) for part in old.split(" "))
        parts = new.split(" ")
        result, count = re.subn(words, lambda m: "".join(p + s for p, s in zip(parts, (*m.groups(), ""))), result)
        if not count:
            raise ValueError(f"casing fix {address:06X}: {old!r} is not in {result!r}")
    if result.upper().replace("'", "") != text.upper():
        raise ValueError(f"casing changes the wording at {address or 0:06X}: {result!r}")
    return result


def contract(text, address):
    """Short forms for casual speakers. The capitals script spells them out, which sounds stiff in a townsperson (D65).

    Only lines in casing.CASUAL change: scholars, nobles, spirits and the talking statues keep the long forms.
    """
    if not any(low <= address < high for low, high in casing.CASUAL):
        return text
    for long, short in casing.CONTRACTIONS:
        # A short form needs a word after it on the same page, and none fits after "where", "what"...: "where she is now"
        text = re.sub(rf"(?<!what )(?<!where )(?<!who )(?<!how )\b{long}(?= [a-z{{])", short, text)
    return text


def is_story(address):
    return address // 0x4000 in STORY_BANKS


def final_wait(rom, address):
    """True when the line at `address` ends with a button wait."""
    stream = [raw for _, raw in tokens(rom, address)]
    return len(stream) > 1 and stream[-2] == b"\x02"


def redirected(rows):
    """address -> text of every line stored in the dialogue banks.

    These are ENTRIES, lines that gained an apostrophe, and lines whose slot was too short for the button wait that ends
    the Japanese line. Without that wait the last page vanishes as soon as the next line starts, so it is put back (D64).
    """
    japanese = JAPANESE.read_bytes()
    lines = _moved(rows, japanese)
    for address, text in sorted(rows.items()):
        text = lines.get(address, text)
        # A record at a bank base opens with the bank's id, so it is left in its slot.
        # A row that breaks off inside a control code has the rest of its line in the next row, so it stays too.
        code = re.search(r"\{(0[3-6][0-9A-F]+)\}$", text)
        broken = code and token_width(bytes.fromhex(code[1]) + b"\0\0", 0) != len(code[1]) // 2
        if (is_story(address) and address % 0x4000 and not broken and not text.endswith("|")
                and final_wait(japanese, address)):
            if address not in lines:
                text = convert(re.sub(r" +", " ", text), address)
            lines[address] = text.rstrip(" ") + "|"
    return lines


def _moved(rows, japanese):
    from vwf_expanded_text import ENTRIES
    from vwf_mixed_text import MIXED_ENTRIES
    lines = {address: text if address in MIXED_ENTRIES else contract(convert(text, address), address)
             for address, text in ENTRIES.items()}
    # The same Japanese line gets the same English: a line written by hand also serves its copies in other scenes, and a
    # reviewed line the copies that have nothing better.
    written, reviewed = {}, {}
    for address, text in lines.items():
        copies = written if address in MIXED_ENTRIES else reviewed
        copies.setdefault(japanese[address:japanese.index(b"\0", address)], text)
    for address in rows:
        if is_story(address) and address % 0x4000 and address not in MIXED_ENTRIES:
            original = japanese[address:japanese.index(b"\0", address)]
            text = written.get(original) or (reviewed.get(original) if address not in lines else None)
            if text is not None:
                lines[address] = text
    for address in sorted(casing.FIXES):
        if address not in lines:
            cased = convert(re.sub(r" +", " ", rows[address]), address)
            if "'" in cased:
                lines[address] = cased
    return lines


def main():
    import insert
    rows = {row[2]: row[4] for row in insert.load_translations()}
    lines = redirected(rows)
    for address, text in rows.items():
        if is_story(address) and address not in lines:
            lines[address] = convert(re.sub(r" +", " ", text), address)
    for address in sorted(lines):
        print(f"{address:06X} {lines[address]}")


if __name__ == "__main__":
    main()
