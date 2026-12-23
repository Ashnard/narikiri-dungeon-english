"""Lines written by hand in upper and lower case, merged last into vwf_expanded_text.ENTRIES (these win).

Text in mixed case is used as it stands; capital text elsewhere goes through tools/dialogue_case.py. Same rules as
vwf_expanded_text.py otherwise. This is where the script rewrite (D63) goes: translate the whole Japanese line, in the
voices of glossary.md, two lines of about 28 characters a page.
"""

MIXED_ENTRIES = {
    # prologue
    0x0A1B0B: "Every child holds great promise.|Children learn from the deeds of their parents,|"
              "and grow up following their example.|All are born as angels, with hearts of pure white.|"
              "Here are two babies.|They are twins, a girl and a boy.|",
    0x0A1BA1: "Yes...|On a clear and lovely night, the stars fell like rain.|",
    0x0A1BCC: "{03D9}And then, the stars truly did fall from the sky!",
    0x0A1BE9: "What a great surprise it was!|You went into the mountains to find the fallen star.|"
              "There you saw a dazzling light.|What a greater surprise it was!|"
              "But that was not all...|Within the light lay two little babies!|"
              "It was the greatest surprise of all!|",
    0x0A1CAF: "'If I leave them here, they will surely come to harm!'|So thinking, you rescued them both.|",
    0x0A1CEC: "You searched far and wide for their parents,|but they were never found.|"
              "And so, being a kind, gentle and wonderful person,|"
              "you decided to raise the two babies yourself.|",
    0x0A1D5E: "Now, give the babies their names.|",
    0x0A1D7C: "The girl, sleeping soundly, is {04DA}.|",
    0x0A1D92: "The boy, full of life, is {04D9}.|Two mysterious babies, from one mysterious night.|"
              "What other mysteries await them?|",
    0x0A1DE6: "The two children grew up strong and healthy.|{04DA} is the sensible one, and {04D9} is the rascal.|"
              "In truth, these two...|They have a special power that no one else has.|"
              "It is a most mysterious power.|You will hear more about it later.|"
              "They have not yet mastered it.|How will you guide them?|"
              "That is up to you! We are counting on you.|",
    0x0A1EC3: "{04D8}...|", 0x0A1ECC: "Hey, Dad...|", 0x0A1ED9: "Papa...|", 0x0A1EE3: "Big Bro...|",
    0x0A1EF1: "Old Man...|", 0x0A1EFC: "Hey, Mom...|", 0x0A1F09: "Mama...|", 0x0A1F13: "Big Sis...|",
    0x0A1F21: "Boss...|", 0x0A1F2C: "Lord...|", 0x0A1F3B: "My Dear...|", 0x0A1F4C: "Grand One...|",
    0x0A1F5B: "Great Leader...|",
    # arriving at the house
    0x09C001: "And now, this place is...|This place is...",       # the scene opens after the bank id byte at 09C000
    0x09C013: "This is {04C005}.|{04D9} and {04DA} live here.|It stands on an island south of Freiland.|"
              "The year is 4408 of the Aselian calendar.|There are no great wars.|It is an age of peace.|",
    0x09C07B: "I'm home!|", 0x09C083: "Welcome back!|",
    0x09C08D: "Huh?|Where did you get him?|",
    0x09C0A0: "This guy?|Heh heh heh! I found him up in the mountains.|He's gonna be my minion!|",
    0x09C0CD: "He's so cute! Look, he has a star on him.|",
    0x09C0E8: "Hey, you're right!|OK! I've got your name!|You're Star Lord Great!|",
    0x09C10E: "Wouldn't a cuter name be better?|",
    0x09C136: "I think he's saying {04DB}.|",
    0x09C151: "{04DB}, huh? Sounds kinda weird...|",
    0x09C168: "Oh well! Nice to meet you, {04DB}!|",
    0x09C17C: "And so...|These two and their pet will set out on an adventure.|"
              "In truth, this {04DB} is...|No, no. It is too soon for that.|"
              "All will become clear in time,|as {04D9} and {04DA} grow up.|",
    # the house tutorial
    0x09C1FE: "Would you like to hear about pet monsters?",
    0x09C215: "The looks and skills of a pet change|with its personality and its form level.|"
              "Its personality has three sides:|friendship, loyalty, and wildness.|"
              "It changes along with {04D9} and {04DA}.|",
    0x09C2A3: "You can read all kinds of guides in this house.|"
              "Stand in front of a bookshelf and press the A Button.|",
    0x09C2DF: "This book, for example, explains what a Narikiri is.|",
    0x09C307: "{04C005} has four rooms.|{04D9}'s room is on the left.|{04DA}'s room is on the right.|"
              "Martel's room is upstairs.|Please go and see it.|Go downstairs to leave the house.|",
    0x09C367: "Please remember this symbol, too.|This is a Memory Stone.|Stand on it to open the save menu.|"
              "If you use Suspend in the menu,|that save data is lost when you resume the game.|"
              "To keep your progress, be sure to save it here.|",
    0x09C415: "Oh! I almost forgot something important.|",
    0x09C42E: "First, are you a man or a woman?|{03D9}1: Man  2: Woman",
    0x09C451: "Next, please tell me your name.|",
    0x09C46B: "Last of all, let us decide what you will be called.|"
              "What would you like {04D9} and the others to call you?|",
    0x09C49D: "If it does not please you, you can change it later.|",
    0x09C4BB: "Just talk to this frog ornament to change it.|",
    0x09C4DD: "And here is some fine advice, just for you.|Hold the A Button while you move to dash.|"
              "Use it when you are in a hurry.|You can also press START to see a map of the area.|",
    0x09C556: "This is {04DA}'s room.|What a charming little room!|",
    0x09C574: "{03D9}{04DA}'s Room",
    0x09C57C: "This is {04D9}'s room.|It is full of all sorts of things.",
    0x09C59C: "{03D9}{04D9}'s Room",
    0x09C5A4: "{03D9}1: Call me by my name, {04D8}.|2: Call me something you'd call family.|",
    0x09C5DE: "{03D9}3: You shall call me something magnificent.|",
    0x09C5F9: "{03D9}3: I'd love something really magnificent!|",
    0x09C616: "{03D9}1: Name  2: Family{01}3: Something magnificent",
    0x09C631: "Then {04D8} it is. Pleased to meet you.|",
    0x09C64A: "{03D9}1: Dad  2: Papa{01}3: Big Bro  4: Old Man",
    0x09C669: "Then Dad it is. Pleased to meet you.|",
    0x09C683: "Then Papa it is. Pleased to meet you.|",
    0x09C69A: "Then Big Bro it is. Pleased to meet you.|",
    0x09C6B5: "Then Old Man it is. Pleased to meet you.|",
    0x09C6CD: "{03D9}1: Mom  2: Mama{01}3: Big Sis  4: Boss",
    0x09C6EC: "Then Mom it is. Pleased to meet you.|",
    0x09C706: "Then Mama it is. Pleased to meet you.|",
    0x09C71D: "Then Big Sis it is. Pleased to meet you.|",
    0x09C738: "Then Boss it is. Pleased to meet you.|",
    0x09C750: "1: Lord  2: My Dear|3: Grand One  4: Great Leader|",
    0x09C780: "{03D9}1: Lord  2: My Dear{01}3: Grand One  4: Leader",
    0x09C7A1: "Then Lord it is. Pleased to meet you.|",
    0x09C7BD: "Then My Dear it is. Pleased to meet you.|",
    0x09C7DB: "Then Grand One it is. Pleased to meet you.|",
    0x09C7F7: "Then Great Leader it is. Pleased to meet you.|",
    0x09C818: "This is a costume case. Outfits are kept here.|"
              "Stand in front of it and press the A Button.|Go on, try it and see!|",
    0x09C864: "I do not mean to meddle, but...|Those two cannot use their power without a costume.|"
              "A plain Narikiri is weak, and earns no CP.|In short, no good can come of it.|"
              "Please dress {04D9} and {04DA} in costumes.|",
    0x09C8E3: "Have you had a good look around {04C005}?|",
    0x09C8FB: "Then let us be off!|Where shall we go first?|",
    # Norn's first words
    0x09C91A: "{04D9}...|{04DA}...|",
    0x09C933: "I am Norn.|You were both born under a dark fate.|It is the destiny that you two must bear.|"
              "The mistakes of a past you do not know...|And the sins that you may yet commit...|"
              "But where the future leads can still be changed.|Will you perish along with your dark fate?|"
              "Or will you carve out a fate of your own?|First, you must meet one of the Time Warriors.|"
              "She is now at the top of the tower.|When you have reached her,|"
              "I shall appear before you once more.|I will tell you the rest then.|",
    0x09CA7F: "......|She has vanished.|For now, let us go outside.|",
    # the house again: the frog's tip and the first two books
    0x09CAAF: "And now!|It is time for some fine and useful advice!|",
    0x09CAD5: "'What a bother, going back to your room just to change!'|Ever thought that, ma'am? (?)|"
              "Well, trouble yourself no more!|",
    0x09CB20: "You can change costumes by talking to this frog, too!|",
    0x09CB3E: "Well now, is that not splendid!|",
    0x09CB61: "{03D9}Read 'What Is a Narikiri?'",
    0x09CB79: "A Narikiri is one who wears all kinds of costumes,|"
              "and can use the skills of each costume's job.|"
              "{04D9} and friends use that power to work as handymen.|"
              "To check on the requests they have taken,|see the Secret Memo in your items.|"
              "How very mysterious!|",
    0x09CC34: "{03D9}Read 'How to Get Costumes'?",
    0x09CC4E: "Here is how to get costumes.|Anything with a costume mark is a costume.|"
              "Buy them in shops, or find them in treasure chests.|"
              "Some are given as thanks for solving a request.|",
    0x09CCC9: "You can also have costumes remade into new ones.|But you cannot do that just yet.|"
              "Please check this bookshelf again in a while.|How very mysterious!|",
    0x09CD43: "You can also have costumes remade into new ones.|Costume shops call this 'made to order'.|"
              "But you need two costumes you have already mastered.|"
              "From your this and your that comes THAT costume!|How very mysterious!|",
    # reworded once small letters and apostrophes were available
    0x0895D5: "A model...|Not just outer beauty...|A person's charm matters...|",
    # wrong meanings: the tailor rents her corner, Dio talks to Silver, and "it can't be helped" is not "no way"
    0x08EBDF: "Um... a costume... Shall I make you one?|Um, you see, I'm... good at sewing.|"
              "I rent a corner of the tool shop for my little business.|I really do... need the money...|"
              "So, if you'd like one... um... how about it?|Do you have two or more mastered costumes?",
    0x08F47B: "The treasure tablet was returned to Silver.|",
    0x08F494: "Tell me.|That oopart... What on earth was it?|{03D9}1: An ancient weapon{01}2: A mysterious device",
    0x08F4D5: "{04D9} nearly told him|that they had destroyed the ancient weapon,|but {04DA} stopped him.|",
    0x08F507: "{04D9} said they had found a most peculiar device.|It was too big to bring back,|"
              "and no one could even tell what it was for.|The whole long story was told to Silver.",
    0x08F57C: "I see... So I was right.|Ooparts really did exist.|Thank you.|Somehow, I feel full of life again.|"
              "I put you to a lot of trouble. This is for your time.",
    0x0A044F: "Is fighting really such a bad thing?|",
    0x0A0464: "{03D9}1: You should avoid a fight, whatever happens.",
    0x0A0481: "{03D9}1: You should avoid a fight, whatever happens.",
    0x0A049E: "{03D9}2: Where there are people, there are fights.|It can't be helped.|"
              "3: I can't say it's wrong to fight to protect something.|",
    0x0A04E4: "{03D9}1: Avoid it  2: Can't be helped{01}3: If it's to protect...",
    0x0A0506: "I'll have to think about it.|",
}
