"""Word lists for the upper and lower case dialogue (D56). tools/dialogue_case.py applies them.

The scripts stay in capitals, because the 2 MiB base, the menus and the name screen only have capitals. The rules give
every sentence a capital; this file holds what the rules cannot know.
"""

# Always start with a capital.
NAMES = set("""
AICHI AIDA AKIMOTO ALBANE ALBATROS ALBATROSS AMI ANU AQUARIUS ARCHE ARISA ARKADINA ASCA ASELIA BANDI BEROBON BIFROST
BRUCE CALYPSO CELIA CHESTER CHIBA CLESS CLOVIS DAN DERRIS DHAOS DIO DIOS DRUAGA ELIZA ELIZABETH ELRON EUCLID EXCALIBUR
FRANCINE FREILAND GALD GIL GILGAM GILGAMESH GORI GUDORA GUSTAV HARU HAYATO HEL HIDETAKA HITOKIRI IFRIT ISHIDUKA
ISHIZAWA ISHIZUKA ISHTAR JAPAN JOHN JOTUNHEIM JUMBO KABBALAH KAI KAZUYA KHARLAN KIKI KIMURA KLARTH KLUE KOICHI KURIKIN
LEO LILITH LUCY LUNA MAGGIE MARCHEN MARIE MARTEL MAXWELL MEL MELISSA MELTIA MIDGARD MIDORI MIGUEL MINT MIRALDO MISTY
MOMO MORRISON MOTOI MUSHIN MUSPEL NADAKI NANCY NARIKIRI NIDAVELL NIDAVELLIR NIFLHEIM NIZAEMON NOICHIGO NORN NYANKO OLIVE
OTAKA OTTO PHANTASIA PITO PLUTO PONTA PUCK PUCKS RAIJINKEN ROBERT RYUICHI SABRINA SAKURABA SAMONJI SCORPIO SEDAM SHIMAMURA
SHIN SHINJI SHINMEN SUBLINA SUZU SYLPH TAKANO TAKEZAKI TAMURA THOMAS TIA TINA TOM TOMO TOMS TORTIS TOSHIKI TREPLEV TRITTEN
TRITTENHEIM UKYOO UKYU ULYSSES UNDINE USAPYON VALHALLA VIRGO VOLT YAGUCHI YGGDRASILL YOKO
""".split())

# Written exactly like this.
FIXED = {word: word for word in "BGM CP GB HP III IQ OK SP STG SYS TP".split()} | {"CDS": "CDs"}

# Lines of casual speakers, start to end (end excluded). dialogue_case.contract() gives them the short forms below.
CASUAL = (
    (0x074000, 0x076300),       # Valhalla in the war and the mining village
    (0x0865F3, 0x0866F0),       # Miraldo
    (0x090682, 0x090D60),       # Valhalla Town
    (0x0916A4, 0x092749),       # the portrait couple and Funk
)
CONTRACTIONS = (
    ("I am not", "I'm not"), ("is not", "isn't"), ("are not", "aren't"), ("was not", "wasn't"),
    ("Do not", "Don't"), ("do not", "don't"), ("does not", "doesn't"), ("did not", "didn't"),
    ("cannot", "can't"), ("could not", "couldn't"), ("would not", "wouldn't"), ("will not", "won't"),
    ("I am", "I'm"), ("I will", "I'll"), ("I would", "I'd"), ("I have tried", "I've tried"),
    ("You are", "You're"), ("you are", "you're"), ("We are", "We're"), ("we are", "we're"),
    ("They are", "They're"), ("they are", "they're"), ("It is", "It's"), ("it is", "it's"),
    ("That is", "That's"), ("that is", "that's"), ("There is", "There's"), ("there is", "there's"),
)

# Capital when used as a name ("Hey, Dad"), small after one of the words in OWNERS ("my dad").
KIN = set("MOM DAD PAPA MAMA GRANDMA GRANDPA GRANNY BRO SIS FATHER MOTHER".split())
OWNERS = set("MY YOUR HIS HER OUR THEIR A THE NO DOG GOOD".split())

# Groups of words that act as a name, also across a line or page break.
PHRASES = """
MEMORY STONE
MEMORY STONES
TIME WARRIOR
TIME WARRIORS
SCOUT ORB
SCOUT ORBS
ARCANA CARD
ARCANA CARDS
A BUTTON
B BUTTON
SECRET MEMO
BLUE CRYSTAL ROD
STAR LORD GREAT
WORLD TREE
GREAT TREE
WITCH TOWER
DEMON TOWER
ZODIAC TOWER
DRUAGA TOWER
TOWER OF DRUAGA
CHAOS CAVE
FIRE CAVE
WATER CAVE
EARTH CAVE
DARK CAVE
ELECTRIC CAVE
TRIAL CAVE
DEMON LORD CAVE
SPIRIT FOREST
SPIRIT WOOD
SPIRIT WOODS
LOST WOODS
WIND VALLEY
VALHALLA PLAINS
VALHALLA TOWN
VALHALLA VILLAGE
OLIVE VILLAGE
EUCLID VILLAGE
TORTIS VILLAGE
EAGLE TOOLS
PALACE GUDORA
PALACE SEDAM
GENERAL BANDI
CHIEF BEROBON
MADAM MISTY
MASTER HAMMER
PRINCESS CELIA
PRINCESS LUCY
FANCY THOMAS
NARIKIRI DUNGEON
WONDER MOMO
BIG BRO
BIG SIS
""".strip().splitlines()
SMALL = {"OF"}              # stays small inside a phrase

# address -> (text after the rules, text wanted), every occurrence. Case and apostrophes only: the wording belongs to the
# scripts. A line that gains an apostrophe no longer fits its old place, so the build moves it to a dialogue bank.
FIXES = {
    0x06525E: [("the ? Is?", "the ? is?")],
    0x064964: [("cant", "can't")],
    0x065ECC: [("F to a.", "F to A.")],
    0x065F16: [("F to a.", "F to A."), ("Rank a", "Rank A")],
    0x066CF8: [("Meltia|if", "Meltia|If")],
    0x0670A3: [("from you|do", "from you|Do"), ("it|joy", "it|Joy")],
    0x0699E8: [("co. Are", "co. are")],
    0x069A7F: [("self|a", "self|A")],
    0x06A4DB: [("me|my", "me|My")],
    0x06AB37: [("Cant", "Can't")],
    0x06CB86: [("|power", "|Power")],
    0x06CC55: [("|do", "|Do")],
    0x06D6C1: [("shadow", "Shadow")],
    0x06D78E: [("shadow", "Shadow")],
    0x06FBCB: [("origin", "Origin")],
    0x0722CA: [("silver", "Silver")],
    0x074022: [("Press a ", "Press A ")],
    0x0743F7: [("|now", "|Now")],
    0x0747FA: [("{04DA}s", "{04DA}'s")],
    0x074B40: [("|is", "|Is")],
    0x075434: [("memory", "Memory")],
    0x075466: [("memory", "Memory")],
    0x075614: [("sorry, memory", "sorry, Memory")],
    0x0757E7: [("name is memory", "name is Memory")],
    0x0760A6: [("|what", "|What")],
    0x0774E3: [("Hold a ", "Hold A ")],
    0x07A9EE: [("|fighters", "|Fighters")],
    0x07AB0F: [("|yes", "|Yes")],
    0x07B133: [("Press start", "Press START")],
    0x07B50D: [("ress a", "ress A"), ("ress select", "ress SELECT")],
    0x07B709: [("ress a ", "ress A "), ("ressing a|", "ressing A|")],
    0x0801D6: [("daughters", "daughter's"), ("fathers", "father's")],
    0x0807C1: [("Toms", "Tom's")],
    0x080AB9: [("collectors", "collector's"), ("|is Usapyon", "|Is Usapyon")],
    0x082C69: [("|what", "|What")],
    0x0835F5: [("shadow, origin", "Shadow, Origin")],
    0x083EFE: [("|grant", "|Grant")],
    0x084098: [("others", "others'")],
    0x08440D: [("Grannys", "Granny's")],
    0x085320: [("|head", "|Head")],
    0x085485: [("|head", "|Head")],
    0x085542: [("|head", "|Head")],
    0x087D77: [("|now", "|Now")],
    0x08803A: [("mans", "man's")],
    0x0894ED: [("Moms", "Mom's")],
    0x089523: [("persons", "person's")],
    0x089E89: [("|he", "|He")],
    0x08A136: [("it|no", "it|No")],
    0x08A2E0: [("|a sorry", "|A sorry")],
    0x08A4F3: [("|as", "|As")],
    0x08A735: [("|just", "|Just")],
    0x08AF94: [("|take", "|Take")],
    0x08F47B: [("silver", "Silver")],
    0x08F507: [("silver", "Silver")],
    0x08F880: [("silver", "Silver")],
    0x09014F: [("persons", "person's")],
    0x0909B5: [("Womans", "Woman's")],
    0x090D4F: [("everyones", "everyone's")],
    0x090043: [("funk", "Funk")],
    0x09347D: [("|now", "|Now")],
    0x0987E2: [("Tell funk", "Tell Funk"), ("Pucks", "Puck's")],
    0x098BBB: [("|great", "|Great"), ("|lame", "|Lame")],
    0x098CCC: [("|great", "|Great"), ("|silly", "|Silly")],
    0x09941E: [("game boy", "Game Boy")],
    0x09AF43: [("origins", "Origin's")],
    0x09D18B: [("|master", "|Master")],
    0x09D85D: [("|put", "|Put")],
    0x0A1271: [("Dont", "Don't")],
    0x0A1557: [("Dont", "Don't")],
    0x0A23FE: [("general", "General")],
    0x0A253F: [("as Father", "as father")],
    0x0A25B6: [("|gather", "|Gather")],
    0x0A2AB1: [("|for my", "|For my")],
}
