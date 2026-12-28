"""Which printed menu strings get upper and lower case, and how (D57). tools/menu_case.py applies this to the main build.

The scripts and the 2 MiB base keep their capitals, as for the dialogue (D56). Only strings that the small-font renderers
draw may be listed: the menu string printer (tools/menu_text.py) and the dialogue renderer.
"""
# (first byte, end, style). Every zero-terminated English string in the range is converted.
#   title     each word has a capital: names of items, skills, costumes, monsters, places
#   text      sentences: descriptions, messages, tactics, one-line labels
RANGES = [
    (0x04D26, 0x04DE7, "text"),        # chest and trial messages
    (0x04DE7, 0x04ED0, "title"),        # dungeon names
    (0x079A0, 0x079D0, "title"),        # map names
    (0x0B432, 0x0BA30, "text"),         # short messages, one string per line
    (0x0C212, 0x0C3A0, "title"),        # costume names, boy
    (0x0C426, 0x0C5A0, "title"),        # costume names, girl
    (0x0C5E0, 0x0C674, "title"),        # Klue's forms
    (0x0C730, 0x0D60A, "text"),         # costume descriptions
    (0x0D7A4, 0x0E498, "text"),         # skill descriptions; the digit in front is data
    (0x0E4B4, 0x0E5DC, "text"),
    (0x0E861, 0x0E978, "title"),        # Secret Memo titles
    (0x0F931, 0x0F960, "text"),         # tactics
    (0x0F96D, 0x0FA58, "text"),
    (0x0FA58, 0x0FA80, "title"),
    (0x0FA80, 0x0FC00, "text"),         # costume descriptions
    (0x145E7, 0x1463C, "title"),        # personalities
    (0x14666, 0x146EB, "title"),
    (0x14715, 0x1479D, "title"),
    (0x1479E, 0x147B0, "title"),
    (0x147D7, 0x14A7D, "text"),         # personality descriptions
    (0x14AA8, 0x14D40, "text"),
    (0x14D5F, 0x14E00, "text"),
    (0x17F80, 0x18000, "title"),
    (0x25554, 0x25C9D, "title"),        # costume names in the change menu
    (0x25E99, 0x26A38, "text"),         # item descriptions
    (0x26A38, 0x26B63, "title"),        # Arcana cards
    (0x26B63, 0x26C75, "text"),
    (0x26C75, 0x26E00, "title"),        # request reward titles
    (0x26E00, 0x26F00, "text"),
    (0x275A4, 0x279A0, "title"),        # item names up to the costume pool
    (0x279A0, 0x27B00, "title"),
    (0x27D00, 0x28000, "title"),        # item names in lists
    (0x37640, 0x37900, "title"),        # Tower of Druaga items
    (0x13DF8A, 0x13DFE0, "title"),      # battle menu
    (0x13DFE0, 0x13E180, "text"),       # battle messages and effects
    (0x13FE00, 0x13FE50, "text"),
    (0x1F8001, 0x1F9200, "title"),      # skill and monster names
    (0x1FA000, 0x1FA7A0, "title"),      # skill names in lists
]

# The name screen (tools/quiz_answers.py). The first 21 pointers are default names and typed answers: the game compares them
# with what the player types, so they stay in capitals. The next 21 are the questions.
QUIZ = (0x0C001, 21)

# Secret Memo pages: eight pointers each. Lines 0-2 are the request, 3-5 the result, then the address and the sender.
QUESTS = (0x0E978, 30)

# Written exactly like this, next to the list for the dialogue (script/casing.py).
FIXED = {word: word for word in "CPU FX HP II IOU KO TP".split()} | {"MAX": "max", "VS": "vs"}
NAMES = {"TAMATAMA", "WARDAMON"}
QUEST_NAMES = {"FUNK", "HAMMER", "MEMORY", "ROSE", "SHINOBI", "SILVER"}     # people and places in the Secret Memo only

# Second lines of a message whose first line does not end the sentence.
CONTINUED = {
    0x0B47C, 0x0B4A2, 0x0B4AA, 0x0B4B9, 0x0B4CB, 0x0B4E0, 0x0B50E, 0x0B520, 0x0B56E, 0x0B596, 0x0B5BD, 0x0B5CF, 0x0B607,
    0x0B61C, 0x0B636, 0x0B668, 0x0B690, 0x0B6AA, 0x0B6BD, 0x0B6F8, 0x0B710, 0x0B728, 0x0B743, 0x0B765, 0x0B779, 0x0B7B2,
    0x0B7CF, 0x0B7EE, 0x0B811, 0x0B832, 0x0B857, 0x0B872, 0x0B8B0, 0x0B8D2, 0x0B8E6, 0x0B91F, 0x0B93C, 0x0B95B, 0x0B97E,
    0x0B99F, 0x0B9C4, 0x0B9DF, 0x0BA1D,
}

# address -> (text after the rules, text wanted)
FIXES = {
    0x0B6D7: [("vs", "Vs")],
    0x0F479: [("wonder typhoon", "Wonder Typhoon")],
    0x0F715: [("demon cave", "Demon Cave")],
    0x14914: [("To be", "to be")],
    0x14BAE: [("Cute", "cute")],
    0x260A2: [("+mp", "+MP")],
}
