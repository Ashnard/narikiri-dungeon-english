"""build_lowercase_test.py: a separate test ROM with the opening scenes in upper and lower case (docs/fonts.md).

Reuses the main build's code with a bigger font: a-z sit on codes 0x61-0x7A and the apostrophe on 0x60. In the original
font those codes are Japanese, so only text the variable-width renderer draws may use them. Every line below is redirected
to the expanded-dialogue bank; all other text stays as in the main build. The main build and its work files are not touched.

Known cost, to solve before a real release: a Japanese save whose party names use the kana on 0x60-0x7A would show
Latin letters in dialogue.

    python -X utf8 tools/research/build_lowercase_test.py    # needs build/topnd_en.gbc from tools/build.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "script")]

import insert  # noqa: E402
import make_font_vwf as font  # noqa: E402
import vwf_expanded  # noqa: E402
import vwf_expanded_text  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402

BASE = ROOT / "build" / "topnd_en.gbc"
OUTPUT = ROOT / "build" / "topnd_en_lowercase_test.gbc"
WORK = ROOT / "work" / "vwf_lowercase"
LOWER = "abcdefghijklmnopqrstuvwxyz"

TEXT = {
    # prologue
    0x0A1B0B: "Every child has great potential.|Children learn from their parents,|and grow by their example.|"
              "All are born angels, pure of heart.|Twins: a girl and a boy.|",
    0x0A1BA1: "Yes...|A night when stars fell like rain.|",
    0x0A1BCC: "{03D9}Stars fell from the sky!",
    0x0A1BE9: "You were astonished!|You went to see the fallen star.|It fell in the mountains...|"
              "You found a dazzling light.|Amazed again!|But that was not all...|"
              "Inside the light were two babies!|Truly stunned!|",
    0x0A1CAF: "You feared for them.|You saved them both.|",
    0x0A1CEC: "You searched high and low.|No parent was ever found.|Being kind and gentle,|"
              "you decided to raise them.|",
    0x0A1D5E: "Now, name the two babies.|",
    0x0A1D7C: "The girl is {04DA}...|",
    0x0A1D92: "The boy is {04D9}...|Two babies, one strange night...|What will their future hold?|",
    0x0A1DE6: "The children grew up well.|Steady {04DA}, wild {04D9}.|These two...|"
              "They had a power no one else had.|...A wonderful power.|...More on that later.|"
              "They can't use it yet.|How will you guide them?|It's up to you! I'm counting on you.|",
    0x0A1EC3: "{04D8}...|", 0x0A1ECC: "Hey, Dad...|", 0x0A1ED9: "Papa...|", 0x0A1EE3: "Big Bro...|",
    0x0A1EF1: "Old Man...|", 0x0A1EFC: "Hey, Mom...|", 0x0A1F09: "Mama...|", 0x0A1F13: "Big Sis...|",
    0x0A1F21: "Boss...|", 0x0A1F2C: "Lord...|", 0x0A1F3B: "My Dear...|", 0x0A1F4C: "Grand One...|",
    0x0A1F5B: "Great Leader...|",
    # arriving at the house
    0x09C001: "So, here|it is...",       # the scene opens after the bank id byte at 09C000
    0x09C013: "This is {04C005}.|{04D9} and {04DA} live here|on an isle south of Freiland.|Year: 4408.|"
              "No wars. Peace.|",
    0x09C07B: "Home!|", 0x09C083: "Welcome!|",
    0x09C08D: "Oh?|Who is this?|",
    0x09C0A0: "This one?|Up in the hills.|My minion now!|",
    0x09C0CD: "Cute. He has a star mark.|",
    0x09C0E8: "It is!|Your name: Star Lord Great!|",
    0x09C10E: "A cuter name|might be best.|",
    0x09C136: "It says {04DB}.|",
    0x09C151: "{04DB}? Odd name...|",
    0x09C168: "OK! Hello, {04DB}!|",
    0x09C17C: "Now then...|These two children and their pet|will set out on an adventure.|"
              "The truth about {04DB} is...|No, not yet.|All will become clear in time,|"
              "as {04D9} and {04DA} grow up.|",
    # the house tutorial
    0x09C1FE: "Would you like to hear about pet monsters?",
    0x09C215: "Pets change form and skills|based on their nature and form level.|They have three traits:|"
              "friendship, loyalty, and wildness.|Their nature changes with|{04D9} and {04DA}.|",
    0x09C2A3: "You can read many guides in this house.|Stand in front of a bookshelf|and press the A Button.|",
    0x09C2DF: "For example, this book|explains the Narikiri job.|",
    0x09C307: "{04C005} has four rooms.|The room on the left is for {04D9}.|The one on the right is for {04DA}.|"
              "Martel has the room upstairs.|Please go and see it.|Go down to leave the house.|",
    0x09C367: "Remember this symbol.|It is a Memory Stone.|Stand on it to save your game.|"
              "The suspend save in the menu|is erased when you resume.|To keep your save data,|"
              "save here at the Memory Stone.|",
    0x09C415: "Oh! I forgot something important.|",
    0x09C451: "Next, please tell me your name.|",
    0x09C46B: "One last question:|What would you like {04D9}|and the others to call you?|",
    0x09C49D: "If you change your mind,|you can change that later.|",
    0x09C4BB: "Just talk to this frog figurine|to change it.|",
    0x09C4DD: "One more tip, just for you.|Hold the A Button while moving|to dash when you're in a hurry.|"
              "Press START to see a map|of your current location.|",
    0x09C556: "This is the room of {04DA}.|What a cute room!|",
    0x09C574: "{03D9}Room of {04DA}",
    0x09C57C: "This is the room of {04D9}.|Look at all the things here!",
    0x09C59C: "{03D9}Room of {04D9}",
    0x09C5A4: "{03D9}1: Call me {04D8}.|2: Call me family.|",
    0x09C5DE: "{03D9}3: Give me a grand title.|",
    0x09C5F9: "{03D9}3: Give me a special title.|",
    0x09C631: "Well then, {04D8}. Please take care of me.|",
    0x09C683: "Well then, Papa. Please take care of me.|",
    0x09C706: "Well then, Mama. Please take care of me.|",
    0x09C42E: "Boy or girl?|{03D9}1: Boy, 2: Girl",
    0x09C616: "{03D9}1: Name  2: Kin  3: Cool",
    0x09C64A: "{03D9}1: Dad  2: Papa  3: Bro  4: Pa",
    0x09C669: "Well then, Dad. Nice to meet you.|",
    0x09C69A: "Well then, Big Bro. Nice to meet you.|",
    0x09C6B5: "Well then, Old Man. Nice to meet you.|",
    0x09C6CD: "{03D9}1: Mom  2: Mama  3: Sis  4: Boss",
    0x09C6EC: "Well then, Mom. Nice to meet you.|",
    0x09C71D: "Well then, Big Sis. Nice to meet you.|",
    0x09C738: "Well then, Boss. Nice to meet you.|",
    0x09C750: "1: Lord  2: My Dear|3: Grand One  4: Great Leader|",
    0x09C780: "{03D9}1: Lord  2: Dear  3: Grand  4: Great",
    0x09C7A1: "Lord, pleased to meet you.|",
    0x09C7BD: "My Dear, pleased to meet you.|",
    0x09C7DB: "Grand One, nice to meet you.|",
    0x09C7F7: "Great Leader, nice to meet you.|",
    0x09C818: "This is a costume case.|It stores your outfits.|Stand in front of it|and press the A Button.|"
              "Go ahead and try it!|",
    0x09C864: "If I may offer some advice...|Without a costume,|the twins can't use their full power.|"
              "A Narikiri is weak|and cannot build CP.|In other words,|there is no benefit.|"
              "Please dress {04D9} and {04DA}|in costumes.|",
    0x09C8E3: "Have you looked around|all of {04C005} yet?|",
    0x09C8FB: "All right, let's go.|Where should we go first?|",
}


def apply_expanded(rom, source, apply=vwf_expanded.apply):
    """The redirect table only takes addresses that start a script row; allow the ones listed in TEXT as well."""
    rows = insert.load_translations
    insert.load_translations = lambda: rows() + [("", "", address, "", "") for address in TEXT]
    try:
        return apply(rom, source)
    finally:
        insert.load_translations = rows


def main():
    if not BASE.is_file():
        raise SystemExit("build/topnd_en.gbc is missing: run tools/build.py first")
    WORK.mkdir(parents=True, exist_ok=True)
    font.OUT = harness.OUT = WORK
    insert.ENGLISH.update({c: ord(c) for c in LOWER})
    insert.ENGLISH["'"] = 0x60
    plain = font.charset
    font.charset = lambda: "".join(sorted(set(plain()) | set(LOWER)))
    font.main()
    # Entries keep their place in the bank; new lines go after the existing ones.
    vwf_expanded_text.ENTRIES.update(TEXT)
    vwf_expanded.apply = apply_expanded
    report = harness.build_full_translated(BASE, OUTPUT)
    print(f"{OUTPUT.relative_to(ROOT)}: {len(TEXT)} lines in mixed case, SHA-1 {report['vwf_output_sha1']}")


if __name__ == "__main__":
    main()
