"""Names spelled out in the main build (D58). tools/menu_names.py measures and installs them.

The 2 MiB base gives every letter a whole tile, so its lists hold seven or eight letters. The main build packs the letters,
and the same tiles hold about eleven. Item and skill lists need no wording here: they show the full names that the
dialogue and the battles already use, except for the items in SHORT_ITEMS, which keep the label of the base.
Names are written in capitals; the tool puts them in upper and lower case.
"""

SHORT_ITEMS = {"STUBBORN BADGE"}

# base name: full name. Lists are eight tiles wide, some headers seven.
COSTUMES = {
    "SWORDMAN": "SWORDSMAN", "FIREMAGE": "FIRE MAGE", "AQUAMAGE": "AQUA MAGE", "WINDMAGE": "WIND MAGE",
    "ROCKMAGE": "EARTH MAGE", "BOLTMAGE": "BOLT MAGE", "FIRE SWD": "FIRE FENCER", "BOLTFIST": "BOLT FIST",
    "HEAD NIN": "HEAD NINJA", "PRIEST": "PRIESTESS", "GALE SWD": "GALE FENCER", "HOLY SWD": "HOLY FENCER",
    "GEOMANT": "GEOMANCER", "SORCRESS": "SORCERESS",
}

# The enemy panel is seven tiles wide.
MONSTERS = {
    "KILLBEE": "KILLER BEE", "NDLSHEL": "NEEDLE SHELL", "SCORPIO": "SCORPION", "DTHSTLK": "DEATHSTALKER",
    "LIZ FLY": "LIZARD FLY", "DSRTWRM": "DESERT WORM", "PSNMOTH": "POISON MOTH", "CENTIPE": "CENTIPEDE",
    "DKSNAIL": "DARK SNAIL", "MOLDRCH": "MOLD LEECH", "ORKJELY": "ORC JELLY", "KILLOWL": "KILLER OWL",
    "PREDATR": "PREDATOR", "WARVULT": "WAR VULTURE", "SCAVNGR": "SCAVENGER", "BLKCLAW": "BLACK CLAW",
    "NITEWNG": "NIGHT WING", "HARPIE": "HARPY", "STARFSH": "STARFISH", "EVILSTR": "EVIL STAR",
    "MANOWAR": "MAN OF WAR", "TANPLNT": "TAN PLANT", "DOOMTOD": "DOOM TOAD", "DSRTKNG": "DESERT KING",
    "SCISHND": "SCISSORHAND", "FRSTKNG": "FROST KING", "GUNGOLM": "GUN GOLEM", "ICEGOLM": "ICE GOLEM",
    "GOLMKNT": "GOLEM KNIGHT", "CLYGOLM": "CLAY GOLEM", "CLYIDOL": "CLAY IDOL", "PUPPET": "PUPPET MAN",
    "EARTHMN": "EARTHMAN", "OAKROT": "OAK ROT", "DEADTRE": "DEAD TREE", "RAFLSIA": "RAFFLESIAN",
    "BELLDON": "BELLADONNA", "NITECAP": "NIGHTCAP", "KUNOICH": "KUNOICHI", "MANDRAK": "MANDRAKE",
    "SWORDLZ": "SWORDLIZARD", "DRAGKNT": "DRAKE KNIGHT", "DRAGNWT": "DRAGONEWT", "DTHTUSK": "DEATH TURTLE",
    "RAGELIZ": "RAGE LIZARD", "SLVRDRG": "SILVER DRAKE", "THNDRDR": "BOLT DRAGON", "AQUADRG": "AQUA DRAGON",
    "GOLDDRG": "GOLD DRAGON", "EVILDRG": "EVIL DRAGON", "ANACOND": "ANACONDA", "TWINSNK": "TWIN SNAKE",
    "KINGCOB": "KING COBRA", "CERBERU": "CERBERUS", "MANTICR": "MANTICORE", "DRK EYE": "DARK EYE",
    "ROAMEYE": "ROAM EYE", "HIDDEYE": "HIDDEN EYE", "GULFBST": "GULF BEAST", "BADLTON": "BADLTONA",
    "REDROPR": "RED ROPER", "ACROPER": "AC ROPER", "BLUEROP": "BLUE ROPER", "CLYDEMN": "CLAY DEMON",
    "WNGDEVL": "WING DEVIL", "CRSDDOL": "CURSED DOLL", "GARGOYL": "GARGOYLE", "ARCHDMN": "ARCH DEMON",
    "BSTMSTR": "BEASTMASTER", "ARCHKNT": "ARCH KNIGHT", "DOOMGRD": "DOOM GUARD", "EVILKNT": "EVIL KNIGHT",
    "HELLMST": "HELL MASTER", "EVILORD": "EVIL LORD", "CHEVALR": "CHEVALIER", "SOULEAT": "SOUL EATER",
    "TARGHST": "TAR GHOST", "SKELETN": "SKELETON", "BONEKNT": "BONE KNIGHT", "BIGZOMB": "BIG ZOMBIE",
    "TIREADD": "TIRED DEAD", "DRAGTOO": "DRAGON FANG", "BONEKNG": "BONE KING", "NIGHTMR": "NIGHTMARE",
    "LYCARG": "LYCARGUS", "BOARBOA": "BOAR BOAR", "GRTTUSK": "GREAT TUSK", "BLKCBUG": "BLACK BUG",
    "VEGGMAN": "VEGGIE MAN", "HELLHND": "HELLHOUND", "COCATRI": "COCKATRICE", "BRNBEAR": "BROWN BEAR",
    "LUKOBOK": "LUKOBOXIS", "CELUNAV": "CELUNAVID", "DTHSICK": "DEATH SICKLE", "SNOWBUN": "SNOW BUNNY",
    "BASILIS": "BASILISK", "HEDGEHG": "HEDGEHOG", "COCADRL": "COCADRILLE", "CRYSCOR": "CRYSTAL CORE",
    "APACHKG": "APACHE KING", "SORCERI": "SORCERESS", "HATAMOT": "HATAMOTO", "LIVSWRD": "LIVE SWORD",
    "FLAMESW": "FLAME SWORD", "BOARCHL": "BOAR CHILD", "R SYLPH": "RED SYLPH", "B SYLPH": "BLUE SYLPH",
    "BLUEKNT": "BLUE KNIGHT", "MAGEGST": "MAGE GHOST", "BLUEWSP": "BLUE WISP", "FAKEISH": "FAKE ISHTAR",
    "REDSLIM": "RED SLIME", "BLUESLM": "BLUE SLIME", "DGSLIME": "DG SLIME", "DYSLIME": "DY SLIME",
    "SORCRER": "SORCERER", "BLCKKNT": "BLACK KNIGHT", "MIRRKNT": "GLASS KNIGHT", "HYPRKNT": "HYPER KNIGHT",
    "LIZARDM": "LIZARD MAN", "REDKNT": "RED KNIGHT", "S DRAGN": "S DRAGON", "B DRAGN": "B DRAGON",
    "REDWISP": "RED WISP", "ANCIENT": "ANCIENT ARM", "GRMLNRA": "GREMLIN LAIR", "FENBEST": "FEN BEAST",
    "FLAMBRG": "FLAMBERGE",
}

# (entry of a pointer table in bank 5, base name, full name): personalities on the costume page, five tiles. The words are
# the ones the dialogue uses (script/personality_labels.py).
PERSONALITIES = [
    (0x146EF, "SEXY", "ALLURE"), (0x1470B, "GAL", "MAIDEN"),
    (0x1463C + 2 * 0, "SHY", "HONEST"), (0x1463C + 2 * 2, "ZEAL", "FIERY"), (0x1463C + 2 * 3, "DRK", "DARK"),
    (0x1463C + 2 * 4, "HEART", "KIND"), (0x1463C + 2 * 5, "NOSY", "CURIOUS"),
    (0x146EB + 2 * 0, "SHY", "HONEST"), (0x146EB + 2 * 1, "PLAY", "PLAYFUL"), (0x146EB + 2 * 4, "CARE", "CARING"),
    (0x146EB + 2 * 5, "NOSY", "CURIOUS"), (0x146EB + 2 * 6, "CHARM", "CHARMING"),
    (0x14798 + 2 * 1, "PALS", "FRIENDLY"), (0x14798 + 2 * 2, "WLD", "WILD"),
]

# Battle messages by their number: (base text, new text). The first five follow the name of the one they happen to, and
# the renderer draws every word of a combined message with a capital. The others stand alone.
EFFECTS = {
    1: ("POISON", "Poisoned"), 2: ("FROZE", "Paralyzed"), 3: ("SLEPT", "Asleep"), 4: ("STONED", "Petrified"),
    17: ("STOPPED", "Stopped"),
    7: ("ATK UP", "Attack up"), 8: ("DEF UP", "Defense up"), 10: ("INT UP", "Intelligence up"),
    11: ("CRIT UP", "Critical rate up"), 16: ("HIT UP", "Accuracy up"),
    18: ("ATK DOWN", "Attack down"), 19: ("DEF DOWN", "Defense down"), 21: ("INT DWN", "Intelligence down"),
    22: ("CRIT DWN", "Critical rate down"), 23: ("HIT DOWN", "Accuracy down"),
    25: ("NOTHING", "Nothing happened"),
}
STOLEN = "Stolen!"          # after the name of an item

# The battle command menu: two columns. "}" goes to the second one, "|" ends a row.
COMMANDS = "Skill}Item|Attack}Tactics|Defend}Run"
