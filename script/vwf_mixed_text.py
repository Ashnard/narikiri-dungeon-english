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
              "Head up to reach Martel's room.|Please go and see it.|Head down to leave the house.|",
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
    # main story: Martel's room, the new places, the masked man
    0x09AC1F: "This is Martel's room.|",
    0x09AC30: "Here stands a statue of the spirit Martel.|Martel is the spirit of the World Tree Yggdrasill.|"
              "They say that in the Dhaos war,|she saved the soul of the defeated Dhaos,|and the star that was his home.|",
    0x09AC9A: "Just now...|Did you not see something?|",
    0x09ACB3: "{04D9} and the others woke up.",
    0x09ACC4: "You can now enter the Fire Cave.|You can now enter the Water Cave.|",
    0x09ACF8: "You can now enter the Earth Cave.|",
    0x09AD13: "A spirit is waiting in the Water Cave.|",
    0x09AD2B: "You can now enter the Earth Cave.|",
    0x09AD46: "A spirit is waiting in the Fire Cave.|",
    0x09AD5F: "You can now enter the Devil's Tower.|You can now enter the Ancient Ruins.|",
    0x09AD8F: "You fools!|Mankind itself is evil!|If you hate evil, then cease to be human!|",
    0x09ADCC: "Who in the world was that?|Whoever it was wore a strange mask.|"
              "That voice, too, sounded familiar somehow...|But let us leave that for now.|",
    0x09AE2B: "You can now enter the Tower of the Zodiac.|",
    0x09AE45: "A spirit is waiting in the Ancient Ruins.|",
    0x09AE5C: "You can now enter the Tower of the Zodiac.|",
    0x09AE76: "A spirit is waiting in the Devil's Tower.|",
    0x09AE8C: "You can now enter the Shadow Cave.|",
    0x09AEA6: "You fools!|Where there is light, there is always darkness!|"
              "A heart that holds light holds darkness as well!|And if you should force that darkness down,|"
              "your heart will only grow twisted!|Do you still not see?|The true nature of man is darkness!|",
    0x09AF29: "You can now enter the Spirit Forest.|",
    0x09AF43: "You fools!|The human heart already overflows with desire.|Even love is only one more desire!|"
              "It is a bargain,|struck so that each may be satisfied!|All is hollow. It exists, and yet it does not.|"
              "That is surely the answer|to Origin's 'nothingness'!|One day, you too shall fall into the empty world!|",
    0x09AFFC: "You can now enter the Demon Lord's Cave.|",
    0x09B017: "<ANOTHER WORLD>|The Tower of Druaga has appeared.|",
    0x09B08F: "You may challenge the Tower{01}of Druaga again and again.",
    0x09B0AE: "Jotunheim, land of giants, has appeared.|Nidavellir, land of dwarves, has appeared.|",
    0x09B0E9: "Please defeat the ruler of Niflheim, land of ice.|",
    0x09B107: "Jotunheim, land of giants, has appeared.|Nidavellir, land of dwarves, has appeared.|",
    0x09B142: "Please defeat the ruler of Muspelheim, land of fire.|",
    0x09B161: "Hel, land of the dead, has appeared.|",
    0x09B178: "Please defeat the ruler of Nidavellir, land of dwarves.|",
    0x09B197: "Hel, land of the dead, has appeared.|",
    0x09B1AE: "Please defeat the ruler of Jotunheim, land of giants.|",
    0x09B1CD: "Bifrost, the bridge to the heavens, has appeared.|",
    0x09B1EB: "The door of the Chaos Cave has opened.|",
    0x09B205: "{03D9}Martel's Room",
    0x09B20F: "{04D8}...|", 0x09B218: "Hey, Dad...|", 0x09B225: "Papa...|", 0x09B22F: "Big Bro...|",
    0x09B23D: "Old Man...|", 0x09B248: "Hey, Mom...|", 0x09B255: "Mama...|", 0x09B25F: "Big Sis...|",
    0x09B26D: "Boss...|", 0x09B278: "Lord...|", 0x09B287: "My Dear...|", 0x09B298: "Grand One...|",
    0x09B2A7: "Great Leader...|",
    # Norn opens the gates of time
    0x09B2BE: "The Time Warrior Arche has lent me her power.|And now...|",
    0x09B2DE: "A gate through time now lies in the Painting of the Sun.|",
    0x09B305: "Stand before the painting and focus your minds.|You will then be able to pass into another time.|",
    0x09B33F: "This is one of the special powers that you possess.|Sadly, no other person can travel through time.|"
              "Not even the Time Warriors.|When you cross over,|I will carry this house along to where you go.|"
              "If you wish to return to your own time...|",
    0x09B3E6: "Pray to this statue of Martel.|",
    0x09B3FE: "Now, the twelve spirits await you.|The first is Sylph, the spirit of wind.|"
              "Focus your minds before the Painting of the Sun.|",
    0x09B451: "The Time Warrior Claus has lent me his power.|And now...|",
    0x09B471: "A gate through time now lies in the Painting of the Stars.|",
    0x09B48F: "The next to await you is Maxwell,|who commands the spirits of earth, water, fire and wind.|"
              "Focus your minds before the Painting of the Stars.|",
    0x09B4E4: "The Time Warrior Cress has lent me his power.|And now...|",
    0x09B503: "A gate through time now lies in the Painting of the Moon.|",
    0x09B521: "The next to await you is Volt,{01}the spirit of lightning.|"
              "Focus your minds before the Painting of the Moon.|",
    0x09B567: "You have both done well to come this far.|",
    0x09B581: "......|What is the matter?|You look so troubled.|",
    0x09B5A6: "The trials of the twelve spirits are over.|Come, let us go.|",
    0x09B5CD: "You are back in the year 4560 of the Aselian calendar.|",
    0x09B5E5: "Yoo hoo! Hey, you two!|",
    0x09B5F5: "Looks like you went and beat the trials of the spirits,|and with flying colors, too!|",
    0x09B628: "Congratulations! Here's a present from me.|Here you go! I made you some {04C004}!|",
    0x09B651: "{04D9}...|{04DA}...|In the trials, the spirits entrusted you|with many kinds of heart.|"
              "Have you thought on them,|and found an answer?|Do you know why you exist,|and what it is you strive for?|"
              "I see...|There is still one more trial that you must overcome.|",
    0x09B71C: "The Chaos Cave has appeared.|And the one who awaits you there...|......|"
              "You must see with your own eyes.|",
    0x09B77B: "How did it feel to meet another you?|As you are now, your hearts are divided,|and you are incomplete.|"
              "Those two called themselves your true selves.|But in truth, there is no such thing.|"
              "Where you live, with whom, and how...|All of these can change it.|"
              "A thing so vague and fragile...|That is what we call the self.|People live as captives of that self.|"
              "Everyone lives within the walls of their own beliefs.|All of it is true...|"
              "And all of it is fleeting.|......|",
    0x09B8A6: "A gate to the Dark Time has opened.|It lies in the Painting of the Clouds.|And at the same moment...|",
    0x09B8D4: "You have now been cast into the Dark Time.|If you wish to return to your own time...|",
    0x09B90F: "Pray to this statue of Martel.|",
    0x09B927: "In the Dark Time,|you will learn of the sins of your past.|It is also one of the futures that you hold.|"
              "But its shape is not certain.|The future is a cloth, woven of threads of possibility.|"
              "Which future will you reach?|That, even I do not know.|",
    0x09B9D3: "{04D9}...|{04DA}...|You crossed time, and broke the chain.|"
              "The waves of time will now set right all that has been.|"
              "You will stand outside of history,|and outside of cause and effect.|You, who will never destroy mana...|"
              "You, who will never threaten the life of a star...|The you of this moment will never have existed.|"
              "But that is not death, nor is it oblivion.|It is a birth.|The birth of a new you.|......|"
              "And with this, my task is done.|Farewell...|Someday, somewhere...|Dios...|Meltia...|",
    # paintings and time travel
    0x09BB4B: "{04DA} is growing these. What lovely flowers!",
    0x09BB65: "Here stands a statue of the spirit Martel.|",
    0x09BB79: "Return to your own time?",
    0x09BB88: "It is now the year 4408 of the Aselian calendar.|",
    0x09BB9E: "Here hangs the Painting of the Sun.|",
    0x09BBAF: "Travel to the time of Sylph?",
    0x09BBC5: "Travel to the time of Claus?",
    0x09BBDC: "It is now the year 4203 of the Aselian calendar.|",
    0x09BBF2: "Here hangs the Painting of the Stars.|",
    0x09BC01: "Travel to the time of Maxwell?",
    0x09BC1A: "Travel to the time of Cress?",
    0x09BC30: "It is now the year 4306 of the Aselian calendar.|",
    0x09BC46: "Here hangs the Painting of the Moon.|",
    0x09BC55: "Travel to the time of Volt?",
    0x09BC6C: "Travel to the time of Suzu?",
    0x09BC81: "It is now the year 4354 of the Aselian calendar.|",
    0x09BC97: "Here hangs the Painting of the Clouds.|",
    0x09BCA6: "Go to the Dark Time?",
    0x09BCB5: "You have crossed into the Dark Time.|",
    0x09BCD1: "{04DB}'s form level is 8.|",
    0x09BCE3: "Inside was {05C072}.",
    0x09BCF2: "{04DB}'s form level is {06E803}.|There was nothing in the treasure chest.|How very mysterious!|"
              "For now, you closed the lid.",
    # Arche in the Witch Tower
    0x07AB07: "{03D9}Changing Room", 0x07AB48: "{03D9}Changing Room", 0x07AB50: "{03D9}Rest Area",
    0x07AB0F: "You can change your costumes here.|...Yes, please, go right ahead!|Change as much as your heart desires!|",
    0x07AB70: "Ummm, let me see...|What's all the rage in Valhalla?|"
              "When it comes to the latest fashion, it just has to be...|",
    0x07ABA1: "Yes, exactly!|But every now and then, there's a weird one.|"
              "You know, the kind that makes you go, 'Why this?'|",
    0x07ABD4: "Huh?|You two are back again?|",
    0x07ABE6: "Could it be that you came to eat my home cooking?|",
    0x07AC05: "Ummm, you said you like {04C004}, right?|OK, then I'm going to go all out!|",
    0x07AC30: "(Arche's cooking...)|Er, well...|It looks like you have guests, so I'll... be heading home.|",
    0x07AC66: "See you, Sublina!|Come again!|",
    0x07AC79: "Oh?|Is there something you need from me?|",
    0x07AC8B: "The parcel was handed over.|",
    0x07AC9A: "Hammer made this, didn't he?|I can tell just by looking.|A swan brooch...|It's the shape he does best.|"
              "It's beautiful...|Oh? Something is engraved on the back.|'I LOVE Y...'|......|Oh, that Hammer!|"
              "A thing as precious as this...|Why couldn't he give it to me himself?|"
              "I'm going back to give him a piece of my mind!|",
    0x07AD80: "Heh heh heh! So you have come at last...|I am the master of this tower!|Just kidding!|",
    0x07ADAC: "What?|What's with the blank stares?|You're supposed to play along at times like this!|"
              "You know, go 'Yikes!!!' and act all shocked!|",
    0x07ADEC: "You are Arche... are you not?|",
    0x07AE01: "Yikes!!!",
    0x07AE0A: "Who are you???|",
    0x07AE14: "I am Norn.|You are Arche... are you not?|{04D9}...|{04DA}...|The time of judgment has come.|"
              "From this moment on...|You must undergo twelve trials.|"
              "Twelve spirits will set them.|They are the Trials of the Spirits.|",
    0x07AE99: "The Trials of the Spirits?|You mean THOSE trials?|",
    0x07AEB1: "Yes.|They test the strength of both body and heart.|"
              "You yourself once overcame the Trials of the Spirits.|Now these two must overcome them as well.|"
              "And I must see where their path leads.|To open the door to the trials, I need your power.|"
              "Please, lend us your aid.|",
    0x07AF64: "Hmmm...|All right, then!|I'll help you out by testing your strength!|"
              "Don't worry! I'll go eeeasy on you!|",
    0x07AFB0: "OK, let's give it our all!|",
    0x07AFBF: "Huh?|Did I overdo it juuust a little?|Come back any time!|",
    0x07AFDD: "Hey, you're pretty good!|At this rate, the Trials of the Spirits|will be a piece of cake!|...Maybe!|",
    0x07B00A: "Well, to put it simply...|You just have to fight twelve spirits and win!|"
              "Biff, bam, boom! Easy as pie!|",
    0x07B044: "Oh, by the way...|What's your very favorite food in the whole world?|Me, I love... fruit punch!|",
    0x07B081: "Hmmm, I see... Then someday,|I'll make some for you!|Well, good luck out there!|",
    0x07B0AE: "Got an Arcana Card!|Arcana 1: The Magician|",
    0x07B0D6: "Huh?|Is something the matter?|You can't get down from this tower?|Is that all? Leave it to your big sis Arche!|",
    # Arche and Sublina, and the voice that speaks to her in the dark
    0x06A016: "...So, anyway...|This was back when I moved into this tower.|Remember that, Sublina?|",
    0x06A048: "Oh...|", 0x06A052: "Hm? What's wrong?|",
    0x06A05C: "I don't think... I was born yet...|",
    0x06A07A: "Oh...|That's right...|", 0x06A08B: "......|", 0x06A09A: "......|",
    0x06A0A9: "Um, you know, Arche...|I envy you!|You've lived so much longer than anyone else, right?|"
              "And you still look just like a young girl...|",
    0x06A0FB: "Yeah... I guess so.|",
    0x06A108: "I've known you ever since I was a child.|But you've never put on grown up airs.|"
              "You always talked to me as an equal.|And you're always so bright and cheerful.|"
              "You've lived such a long time.|So many sad and awful things must have happened, too.|And yet...|",
    0x06A1A1: "Well, maybe there were some...|",
    0x06A1B1: "But I've forgotten nearly all the bad stuff!|And in its place, I've got happy memories.|"
              "Lots and lots and LOTS of them!|",
    0x06A1FE: "I envy you...|I really, truly do!|",
    0x06A219: "Ahem!|And that is the secret of my youth!|Just kidding!|",
    0x06A23D: "Hee hee...|Talking with you always cheers me up, Arche.|",
    0x06A263: "Oh, I'd better go home and start on dinner.|I'll come again soon.|",
    0x06A291: "Bye bye!|See you sooon!|",
    0x06A2A3: "......|Somehow, that brought back a lot of old memories...|"
              "Time doesn't flow the same for me as for the others.|Everyone will be gone someday...|",
    0x06A2FB: "Chester...|I want to have a fight with you, just one more time...|",
    0x06A31A: "There is no such thing as forever.|"
              "Friendship and love alike{01}will end in bitter parting.|The stronger the bonds between people...|"
              "The more often their hearts touch...|The greater the pain that awaits them.|In that case...|"
              "Would it not be better|if such things had never existed at all?|",
    # Chester
    0x081F61: "{03D9}Fencing School", 0x081F6E: "{03D9}Church", 0x081F76: "Open the save menu?",
    0x081F86: "Hm? What's the matter?|Are you two lost?|",
    0x081F9E: "You are Chester... are you not?|",
    0x081FB4: "Whoa!|Who's there?|",
    0x081FC2: "I am Norn.|Chester the archer.|I hear that you now care for children|"
              "who lost their parents in the war.|You are one who understands how such children feel.|"
              "You have more than simple kindness.|You also know when to be stern.|"
              "It seems your own childhood was full of hardship.|Chester, these children...|"
              "They are to undergo the Trials of the Spirits.|Please, be their guide.|",
    0x0820B5: "The war may be over, but it's no time to cheer.|A lot of children lost their parents.|"
              "They're covered in wounds.|And the worst of them are in their hearts.|"
              "After a war or a disaster,|the world doesn't just go back to how it was.|"
              "Wounded hearts can drive those kids to crime.|Stealing... violence...|But you know what's worst of all?|"
              "They start making excuses, saying it's not their fault.|They blame everything on somebody else.|"
              "That's just running away.|I don't want there to be any more kids like that.|......|"
              "Because I was one of them myself...|",
    0x082221: "Oops, I got carried away and talked too much.|Anyway, I'd better give you this.|"
              "It's a Mystery Pot. Its inside and outside are one.|You'll need it to enter the Mystic Tower.|",
    0x082288: "Got the key to a dungeon!",
    0x0822A3: "By the way, shouldn't you meet Cress, too?|He's out at the moment.|Come back here again later.|",
    # Cress, and what the Dhaos war was about
    0x0822E7: "Hello there. Chester told me about you.|You're the ones taking the Trials of the Spirits, right?|",
    0x08231A: "You are Cress... are you not?|",
    0x08232E: "This feeling...|I've felt it somewhere before...|Who... are you?|",
    0x08235A: "I am Norn.|Cress, swordsman of time.|I have a favor to ask of you.|"
              "Please tell these children about the Dhaos war.|Why did Dhaos start that war?|"
              "What was it that he sought,|even at the cost of his life?|"
              "It means a great deal|for these children to know the answer.|Please, Cress.|",
    0x082D13: "Mint!|You don't have to trouble yourself like this!|",
    0x082D31: "They all think only of themselves...|You're only human, too.|You're just an ordinary girl!|"
              "They can't just lean on your kindness forever.|They should at least...|",
    0x082419: "So you know that Chester and I,|and a girl named Mint, who is at the church,|"
              "traveled across time and fought Dhaos.|",
    0x08246E: "What?|You've met Claus, and even Arche in the future?|",
    0x08248C: "First that woman, and now this...|Just what are you two?|......|It was just after our final battle with Dhaos.|"
              "Dhaos had used up the last of his strength.|Mint went to his side...|",
    0x0824FF: "Dhaos had come to destroy magitech.|And there was one more thing...|He wanted to obtain the Great Harvest.|"
              "It's the source of life of the World Tree, Yggdrasill.|You could call it a seed, I suppose.|"
              "The World Tree of his own star had withered.|Dhaos sought the seed to bring it back to life.|"
              "Even if our world were to lose its mana,|all we'd lose is the power of magic and magitech.|"
              "But on his star, it was different.|Losing mana threatened the life of the star itself.|"
              "He was fighting to save his world.|And on that star, people were waiting to be saved.|"
              "To them, we were the ones who shattered their hope.|In other words, I think WE were the villains.|"
              "Of course, I don't regret what I did.|But still...|It made me think about how I see things.|"
              "I never thought my justice was always right.|But that I might be standing on the side of evil...|"
              "I had never even imagined it.|It proves I wasn't looking at the wider world.|"
              "All kinds of people live in this world.|They all have their own ideas and their own reasons.|"
              "It sounds obvious,|but it's something we easily forget.|",
    0x08279C: "Oh, that's right. I was asked to keep this for you.|",
    0x0827B7: "It's called the Blank Mirror.|That's a strange name, I know...|"
              "But they say it's a mirror that shows the truth.|If you take it with you,|"
              "you should be able to enter the Devil's Tower.|",
    0x082818: "Got the key to a dungeon!",
    # Mint
    0x082833: "You are Mint... are you not?|",
    0x082847: "......|Yes, I am.|",
    0x082856: "I am Norn.|Mint, great healer, chosen by the unicorn.|I am glad to have met you.|",
    0x082898: "Great healer...|It is painful for me to be called that.|",
    0x0828B6: "There is sorrow in your eyes.|Why is that?|Your kindness and compassion are truly warm.|"
              "And yet, for that very reason,|I feel your sorrow all the more.|",
    0x082928: "Forgive me...|Allow me one small glimpse|of the reason for your sorrow.|",
    0x082959: "Ohh, my body feels so much lighter!|Thank you, Lady Mint!|",
    0x082981: "Mint, why don't you rest for a bit?|",
    0x082999: "I'm sorry, Cress.|I've made you worry about me.|",
    0x0829B9: "So many people come to you for help.|That's a good thing, but...|",
    0x0829E0: "Ah, Lady Mint. Please, hear me out.|You see, my son told my grandson...|"
              "'You're not to see your grandpa ever again!'|It's true that I was hard on my son, long ago.|"
              "But never to see my grandson again...!|I'm... I'm just so lonely...|",
    0x082A82: "Um, Miss Mint...|The thing is...|Mom and Dad are going to live apart.|"
              "They were always fighting, so...|I don't mind them living apart.|But they both tell me, 'Come with me.'|"
              "Which one of them should I go with?|The truth is...|I hate them both.|"
              "Miss Mint, I know my parents are alive...|But could I stay here with you?|",
    0x082B67: "Mint! Can you believe this?|My daughter built a new house,|and my room is waaay off in a corner!|"
              "And it's only THIS big!|I paid for nearly all of that house!|"
              "And she acts like she grew up all on her own!|Honestly, children... They're all so ungrateful.|"
              "Oh, and another thing, and another, and another...|",
    0x082C2F: "That was... really something.|Chester and I only have children to deal with.|"
              "Maybe we have it easier.|",
    0x082C69: "Cress...|I've been thinking.|It's true that I have the power to heal the body.|"
              "But can I heal people's hearts?|I feel just how powerless I am...|Old people who are all alone...|"
              "Parents and children who quarrel...|What should I do for them?|",
    0x082D82: "Thank you, Cress.|But please, don't say any more.|I want to think... just for a little while.|",
    0x082DC0: "There is only so much that one person can do.|But you have Cress.|"
              "And you have many friends and companions.|When all work together, great things can be done.|"
              "That is something you should already know.|And above all, if your smile were to fade...|"
              "Many people would be saddened.|And besides...|It is about time you noticed your own happiness.|"
              "It may be nearer to you than you think.|",
    0x082EC3: "Um... er...|",
    0x082ECF: "Who was that person...?|......|But she is right.|Even if my power is only small...|"
              "As long as there is someone who needs it,|I mustn't stand still.|Living for the sake of someone else...|"
              "That is my own happiness, too.|Just as it once was for my mother...|",
    0x082F77: "Let me tell you some words.|You will need them to meet the spirit of light.|"
              "'I seek the sun.|I am the eternal traveler.|Gate of light that stopped time,|open here...'|",
    0x082FE8: "Got the password to a dungeon!",
    # Mint and Cress, and the voice that envies her
    0x069DFC: "Mint...|You look like you're feeling better.|I'm so glad.|",
    0x069E1B: "I'm sorry for making you worry, Cress.|Norn told me something.|"
              "There is only so much that one person can do.|When all work together, great things can be done.|",
    0x069E8A: "That's right, Mint!|Don't carry everything all by yourself.|You can lean on us as much as you want.|"
              "I'll help you however I can, any time!|",
    0x069EDD: "Cress...|",
    0x069EEA: "Because, Mint, you're... very dear to me.|",
    0x069F05: "......|My... my own happiness...|",
    0x069F44: "Huh?|Oh, n... never mind...|",
    0x069F5D: "Your face is all red.|Do you have a fever?|",
    0x069F70: "N... no, it's nothing...!|",
    0x069F89: "What a naive woman...|So many people need her.|So many people love her.|What has she to worry about?|"
              "She does not understand|how it feels to be loved by no one...|"
              "To be needed by no one in the whole world...|She does not understand.|She does not know...|",
    # Claus
    0x085D92: "{03D9}Claus's House",
    0x085DDA: "You...!|",
    0x085EA3: "These two bear the weight of a terrible sin.|And of the six Time Warriors,|"
              "you should know more about it than anyone.|",
    0x085F70: "I can believe that.|After all, I have crossed time myself.|",
    0x085FB9: "...No! That can't be!|", 0x085FC2: "I see...|So it was mana...|",
    0x085FF0: "These children...|They must find their true selves on their own.|"
              "That is why I seek the help of you Time Warriors.|Claus... please, believe me.|",
    0x086414: "Hm? What is it?|A stone tablet?|This is a very old one.|......|"
              "Hmmm, this is...|It comes from the ancient city of Thor...|",
    0x08645F: "I have it!|The symbols read like this:|'In the ruins sleeps a delta,|nearest to the direction of death.|"
              "Whoever touches it shall see a great power.'|A delta is a triangle...|"
              "And the 'direction of death' must mean north.|So, 'the northernmost triangle'. That should be it.|"
              "And while we're at it...|In case you come across these symbols again,|"
              "let me teach you how to read them. But...|You won't understand them without the Decode skill.|",
    0x08655D: "You learned how to read the ancient letters.",
    0x086577: "Did you find what you were looking for?|A delta is a triangle...|"
              "And the 'direction of death' must mean north.|So, 'the northernmost triangle'. That must be it...",
    0x0865CD: "Well, nothing ever ends in a neat 'happily ever after'...",
    0x0868D4: "{03D9}Ask Milard about the crystal?",
    0x0868EF: "It's a type of stone called quartz.|Crystal is another name for it.|"
              "The raw stones are polished|to make ornaments, lenses and so on.|"
              "Come to think of it, a boy here named Puck has one.|It used to belong to Claus,|"
              "but Puck wanted it so badly that Claus gave it to him.|",
    0x08698A: "{03D9}Ask Milard about Claus?",
    0x0869A4: "Claus used to do research on magic.|He wanted ordinary people|to be able to use powers like magic.|"
              "To command fire and wind...|That was the goal of his research, and his dream.|"
              "And what he arrived at in the end...|was the art of summoning spirits.|"
              "I hear he has already ended his pacts with the spirits,|and sealed the art away.|"
              "But there are plenty of other things to study.|You could put it like this...|"
              "As long as there is curiosity,|a scholar's dream never ends.|",
    0x086AC4: "To command fire and wind...|In terms of costumes, that would be the Sorcerer.|",
    0x086AF7: "You got a hint for the made to order Claus costume!",
    0x08313F: "You got a hint for the made to order Chester costume!",
    0x083252: "You got a hint for the made to order Cress costume!",
    0x0833BC: "You got a hint for the made to order Mint costume!",
    0x083461: "You got a hint for the made to order Arche costume!",
    # Claus and Milard, and the voice that never knew a parent
    0x06A3B6: "Claus, isn't it time you got some rest?|",
    0x06A3C8: "No... just a little longer.|I want to finish putting this together.|",
    0x06A3E8: "You forget the time and everything else|when you're doing research.|"
              "But please don't forget this.|Your health comes first, above all.|",
    0x06A425: "......|",
    0x06A434: "What? Were you laughing just now?|",
    0x06A446: "No, what you said just reminded me of my father.|",
    0x06A464: "Say, Milard...|You know about my father, don't you?|",
    0x06A488: "Yes. Your father was a scholar, too.|A famous one, who studied plants.|But you never... you felt...|",
    0x06A4DB: "Yes. I was never fond of my father.|No, that's not quite right... Perhaps I hated him.|"
              "He was so lost in his research|that he never looked back at his family.|"
              "He would be gone for ages, searching for some flower.|"
              "Or he would shut himself up in his study for days.|I have no memory of him ever playing with me.|"
              "But more than anything...|'Was my mother ever happy?'|That thought never left my mind.|"
              "My mother was always worrying about him.|Yet his head was filled with nothing but research...|",
    0x06A60F: "But life is ironic...|I was supposed to hate my father.|"
              "Yet I became a scholar like him, if in another field.|And you, Milard...|"
              "I make you worry in just the same way.|",
    0x06A675: "Listen, Claus...|Only your mother could know how she really felt.|"
              "But I'm sure she wasn't unhappy.|Just to watch the back of someone|who has given his all to something...|"
              "Sometimes, that can be happiness, too.|And above all, your mother...|"
              "She loved your father for the man he was.|",
    0x06A727: "Do you think so...?|",
    0x06A732: "Somehow, I understand her.|No... I feel as though I do.|",
    0x06A761: "......|",
    0x06A770: "That's my research partner for you.|Or should I say, my partner in life?|",
    0x06A7AC: "Oh! K... Claus!|What are you saying...!|",
    0x06A7C9: "Ha ha ha!|Even I can say something like that once in a while.|",
    0x06A7EE: "I... I... I'll go make some tea!|",
    0x06A808: "Nothing is closer to love than hatred.|Nothing is closer to hatred than love.|"
              "He finds a part of himself|in the father he thought he hated.|"
              "In a way, that too is the bond of parent and child.|But...|"
              "What of those who never knew a parent?|Whom are they to love?|Whom are they to hate?|",
    # Chester and Ami
    0x06A8A9: "Happy birthday, Ami.|Here, this is for you...|",
    0x06A8C1: "Wow!|Thank you, Big Brother!|",
    0x06A8D5: "Would you rather have had a teddy bear or some sweets?|",
    0x06A8F3: "Big Brother!|I'll have you know I'm a proper lady now!|",
    0x06A918: "Ha ha! Sorry, sorry!|But Cress and I put our heads together, you know!|"
              "We wondered what we should get for you...|",
    0x06A95B: "......|",
    0x06A96A: "Um... Big Brother... I'm sorry.|",
    0x06A980: "What's wrong?|Don't you like it?|",
    0x06A998: "No... It's not that.|When I was little, you asked me|what I wanted for my birthday.|"
              "And I said, 'I want a mom and dad'...|",
    0x06A9E0: "Is that all?|You've been worrying about that?|",
    0x06A9FA: "You were just as lonely without them as I was.|But I...|"
              "I only thought of my own feelings and was selfish.|Every time my birthday comes, I remember it.|"
              "How sad you looked back then...|I can't forget it.|",
    0x06AA7F: "Come on, Ami...|You were just a little kid. Forget about it.|",
    0x06AAA4: "Hey, that's right! The other day...|Everyone in the village planted trees in the forest.|"
              "This time of year, they bloom with pretty flowers!|From now on, those flowers will be there every year|"
              "to celebrate your birthday!|So on your birthdays, think of those flowers.|",
    0x06AB37: "...OK! I will!|I can't wait!|",
    0x06AB4E: "But Ami's birthday never came again.|The flowers bloom...|but Ami is not there...|",
    0x06AB87: "In place of the sister who died,|he looks after all those children.|"
              "Is he filling some part of himself that he lost?|Is it for their sake?|Or is it for his own?|",
    # Suzu and her parents
    0x06ABF5: "Father! Mother!|Please, do not take any more lives!|",
    0x06AC1A: "Father? Mother?|I do not know you, girl!|If you mean to stand in our way...|Then die!!!|",
    0x06AC55: "(S... Suzu...)|(Cut us down...)|(We were controlled,|but we have taken many lives.)|"
              "(The sins of the clan must be ended|by the clan's own hand!)|",
    0x06ACB2: "But... Father... Mother...|",
    0x06ACC8: "(Strike!)|(A ninja must always be without pity!)|",
    0x06ACEE: "(Now, Suzu... Hurry...)|",
    0x06AD02: "What's the matter, brat?|If you won't come to us, then we'll come to you!|",
    0x06AD22: "Father... Mother...|......|Father! Mother!|Prepare yourselves!|",
    0x06AD52: "And was that all right?|",
    0x06AD5E: "That is... my fate.|It is the destiny of a ninja...|",
    0x06AD79: "Was that truly... all right?|",
    0x06AD8E: "Everyone lives with some wound in their heart.|",
    0x06ADAD: "Your true heart is still in darkness.|You show it to no one.|No one knows of it.|"
              "Perhaps not even you yourself...|",
    0x08354D: "{03D9}Open the save menu?",
    0x08355F: "Welcome. Please, come in...|",
    0x083573: "I thought it was about time for you to arrive.|......|And also... there is a woman with you...|",
    0x0835B3: "I am Norn.|Suzu, the kunoichi...|Your senses are as sharp as they say.|",
    0x0835DC: "...That is because...|I am a ninja.|",
    0x0835F5: "These children have taken on the trials.|They have met many spirits on their way here.|"
              "Volt, Shadow, Origin and Pluto|are all that remain.|Suzu, you were entrusted with a key.|"
              "Please give these children|the key to the Thunder Cave.|And one thing more...|"
              "You are close to them in age.|Meeting Cress and the others gave you something.|"
              "I hope that these children will find it, too.|",
    0x0836D6: "......|I was a child, in body and in heart.|I was bound by the laws of the ninja,|"
              "and I kept my heart closed.|But then I traveled with them...|"
              "I learned how wide people's hearts and minds can be.|"
              "The world is wide. It is full of people,|and full of chances to meet them.|"
              "We meet others, and we part, over and over...|I believe that is how people grow up.|",
    0x0837BB: "I will teach you a spell for your trial.|'The sword opens.|Time tells. Death comes.'|"
              "This spell opens the door of the Thunder Cave.|",
    0x083812: "Got the password to a dungeon!",
    0x083830: "The ties between people are strange things.|Sometimes they seem to be fate.|"
              "Sometimes they seem to be ours to find.|I wish for you both...|"
              "that you will have many wonderful meetings.|",
    0x08389B: "Please wait.|",
    0x0838A7: "You there...|What is it that you want?|",
    0x0838C0: "...I am speaking to you.|",
    0x0838CE: "Ukyu?|???????|",
    0x0838DF: "You are...|You are a 'shadow'...|......|Why are you with these children...?|......|"
              "No, I will not ask.|You must have your reasons.|If so, I will not pry any further...|",
    0x083A09: "Welcome.|So at last you are going to enter the Spirit Forest.|That forest is so vast|"
              "that some call it the Forest of the Lost. Take care.|This is the second key in my keeping...|"
              "'Come play with me,|O parentless sparrow.'|It is a short kind of poem, called a haikai.|"
              "Its author lost his mother when he was very small.|They say he longed for a parent's love all his life.|"
              "And then there is the sparrow.|We think of it as a bird that lives close to people.|"
              "But in truth it is wary,|and does not easily grow attached to them.|"
              "'Come play with me,|O parentless sparrow.'|I feel strongly drawn to these few words.|"
              "I can sense so many meanings in them.|And this... is the phrase|"
              "that opens the door of the Spirit Forest.|",
    0x083BB7: "Got the password to a dungeon!",
    0x083BD5: "'Come play with me,|O parentless sparrow.'|This is the phrase that opens{01}the Spirit Forest.|",
    0x083C0C: "The ties between people are strange things.|Sometimes they seem to be fate.|"
              "Sometimes they seem to be ours to find.|I wish for you both...|"
              "that you will have many wonderful meetings.|",
    # the twelve spirits
    0x07BBD5: "Are you the ones who take the Trials of the Spirits?|I am Sylph, the spirit of wind.|"
              "Please, show me your courage.|",
    0x07BC20: "Please, show me your courage.|",
    0x07BC3B: "You have shown me your courage.|You two are Narikiri.|You have a special power,|"
              "the power to become many different things.|Costumes only give that power its outer shape.|"
              "The true power lies within your hearts.|It means knowing how many others live and think.|"
              "It means feeling joy, and feeling pain.|When you understand even the life|"
              "of the one you have become...|Then you will be able to bring out your true power.|"
              "The spirits you have yet to meet|will also speak of many feelings and many hearts.|"
              "First, from me, Sylph, I give you the heart of wind.|It is 'a heart that is free'.|"
              "To you, who have strong hearts and strong bodies...|May good fortune be with you always.|",
    0x0ABD46: "Who are you?!|I am Efreet, the spirit of fire!|Oho! So you are here for the Trials of the Spirits!?|"
              "It has been a long time! My blood is boiling!|Come!|Show me your power!|",
    0x0ABDA6: "Come!|Show me your power!|",
    0x0ABDBB: "I see!|I have taken the measure of your power!|Remember this well!|The heart of fire is fighting spirit!|",
    0x0ABDF4: "A Fiery side has awakened in {04D9}!|",
    0x087D77: "One step closer, and I shall cut thee down!|...That is what I would say at any other time.|"
              "Are ye the ones who take the Trials of the Spirits?|I am Undine, the spirit of water!|"
              "Now then, let us see how skilled ye are!|",
    0x087DED: "Now then, let us see how skilled ye are!|",
    0x087E07: "Hearken well to my words.|The heart of water is 'a mind at peace'.|"
              "The wild and surging wave is water.|The stillness of a mirror, that too is water.|"
              "Keep thy heart as calm and clear as quiet water.|",
    0x07751A: "Hey! Who's that walking into my turf!?|Who are you guys?|......|Oh! You're the ones taking the trials?|"
              "Boy, you gave me a scare!|OK then, wanna give it a go?|",
    0x07756D: "OK then, wanna give it another go?|",
    0x077581: "Ow ow ow ow! You got me!|You guys win!|Ummm, let's see. The heart of earth...|It's 'being thankful'!|"
              "Thanks for the gifts of the earth.|Thanks for the beautiful water.|Thanks for the blessing of fire.|"
              "Thanks for the gentle wind.|Never, ever forget to be thankful!|"
              "Do that, and every day will be fun and wonderful!|'Thank you'... It's a nice thing to say, isn't it?|"
              "OK then, bye byeee!|",
    0x070F63: "Well now... Shall we get started?|",
    0x070F79: "Ow, ow, ow... Phew!|My, that was quite a blow.|My words to you are 'an inquiring mind'.|"
              "'What is it?' and 'Why is it so?'|Always treasure that feeling.|",
    0x070FCD: "A Curious side has awakened in {04D9}!|", 0x070FE2: "A Curious side has awakened in {04DA}!|",
    0x070FF7: "Oh, that's right!|Now then, there is something I would like you to learn.|"
              "It is the way that time works.|'If you go back in time, you can change the past.'|"
              "Is that what you think?|Ho ho ho! I'm afraid that is wrong.|Suppose you trip and hurt yourself.|"
              "So you go back to yesterday,|to tell yourself to be careful and not fall.|"
              "And there lies the problem. It makes a contradiction.|Why did you think of going back in time at all?|"
              "Because you had fallen and hurt yourself.|If the you of yesterday is never hurt...|Then of course...|"
              "The you who goes back to give the warning|would not exist, either.|In other words,|"
              "even if you go back in time,|a result that has been decided cannot be undone.|"
              "To put it another way, there are parallel worlds.|'It is not the past that changes,|"
              "but the place where you are.'|That is how it works.|You two have been moving between parallel worlds.|"
              "In other words, along the axis of 'possibility'.|Worlds that might have been, and worlds that may yet be.|"
              "By rights, out of all those possibilities,|a person is allowed to be in only one.|"
              "I can't say I approve|of all this hopping about.|Well now, that is the end of my lecture.|",
    0x0712B8: "So you search again and again|in a place you have already been?|"
              "Would that be your inquiring mind at work?|Be sure to visit new places, too.|"
              "That is also an inquiring mind.|Farewell...|",
    0x07207A: "I am Aska, the spirit of light.|I know why you have come.|Defeat me...|and so achieve your goal.|",
    0x0720CC: "May the light be with you.|",
    0x0720D9: "My words to you are 'a heart that takes up challenges'.|Believe in your own possibilities.|"
              "And if you never give up,|and keep on trying...|Those possibilities will grow,|"
              "and one day they will come true.|The light of the future is with you.|",
    0x07217C: "This is a very lonely place.|My heart is at peace when you come to visit.|"
              "But there are things that you must do.|Do not forget the heart that takes up challenges.|Farewell.|",
    0x0736C7: "Welcome.|I am Luna, the spirit of the moon.|Moonlight is a guide that lights the road at night.|"
              "But at the same time...|They say that moonlight also brings people madness.|"
              "I hope that I may be a guide to you.|",
    0x073757: "In the name of the moon, I shall guide you.|",
    0x073771: "The moon...|It is beautiful, and it is sad.|The moon...|It is beautiful, and it is frightening.|"
              "The words of the moon are 'a heart that wavers'.|There is not one single road, or one single way.|"
              "You must choose from among many.|A life without doubts is an empty one.|For now...|"
              "In the name of the moon, I shall guide you.|",
    0x073823: "Allure has awakened in {04DA}!|",
    0x07385D: "You have come here once again.|That too is one choice.|I cannot tell you if it is right or wrong.|"
              "It is your own heart that wavers.|Please, find an answer that is yours.|",
    0x06CB2C: "Bababa bibibi babababu...!|Bibibi bebebe bibibaba...!|(I AM VOLT! SPIRIT OF LIGHTNING!)|"
              "Bebebe bibibi babababe...!|(I TEST YOUR POWER!)|",
    0x06CB86: "Bebebe bibibi babababe...!|(I TEST YOUR POWER!)|",
    0x06CBA7: "Bibibi babababa bebebe...!|Bababa bibibi bebebibi...!|(YOU BEAT ME! YOU ARE THE WINNER!)|"
              "Bububu bababa bebebubu...!|Bibibi bebebe bubububa...!|(VOLT GIVES YOU 'INVENTION'.)|"
              "(IT IS THE WISH TO CREATE THINGS.)|",
    0x06CC55: "Bababa bebebe bubububa...!|Bibibi bebebe bibibibi...!|(DO NOT FORGET 'INVENTION'.)|(IT IS PROGRESS.)|",
    0x06D6C1: "I, name, Shadow.|You, think. Trial.|You, what do?|Trial, destiny. I, fight.|",
    0x06D6F7: "Trial, destiny. I, fight.|",
    0x06D709: "I, destiny, show you.|Darkness... Words...|Light, is. Darkness, is.|Light, strong. Darkness, deep.|"
              "Both, together...|That, 'balance'. Even. Equal. Level.",
    0x06D78E: "I, Shadow.|Darkness... Words...|You, I tell.|Again and again...|",
    0x06D7BF: "Light, is. Darkness, is.|Light, strong. Darkness, deep.|Both, together...|"
              "That, 'balance'. Even. Equal. Level.|You, go. Come again.|Shadow, again and again...|",
    0x06E4C6: "This place leads to the netherworld!|I am Pluto, king of the underworld!|"
              "Are you the ones who seek the truth?|A trial awaits all who would reach the truth!|"
              "I, Pluto, shall see what you are made of!|",
    0x06E53C: "I, Pluto, shall see what you are made of!|",
    0x06E558: "I shall show you!|The truth of the heart!|Two things can never be cut away from it.|"
              "They are fear, and desire!|People fear death, and so they strive to live.|"
              "People wish to fulfill their desires,|and so they strive to live.|That, too, is truth!|"
              "But never let fear and desire rule you...|Make them the source of your own power!|",
    0x06E636: "This place leads to the netherworld.|It is no place to visit time and again!|"
              "When the black wind of this world wraps around you,|"
              "your souls will sink into its depths!|Begone!|",
    0x06FB0C: "You who are lost,|listen to the words that guide you.|"
              "If you only press straight on,|you will never see the light.",
    0x06FB4A: "Life is like walking a long road|with a heavy burden on your back.",
    0x06FB74: "Where there is a beginning, there is an end.|From the moment it begins,|the end is already there.",
    0x06FBCB: "I am Origin...|I govern the root of all things.|"
              "Have you grasped something on your journey so far?|What might that thing be?|"
              "Show me the answer...|And show yourselves!|",
    0x06FC39: "Now, show me your answer!|",
    0x06FC4A: "I see. It seems you have grasped something,|in your own way.|The word I give to you is 'no mind'.|"
              "To have nothing, to think of nothing...|It is a heart that is empty.|I govern the root of all things.|"
              "You may find it strange|that I should speak of nothingness.|Think about it for yourselves.|",
    0x06FD08: "Have you found the answer to 'no mind'?|To have nothing, to think of nothing...|"
              "It is a heart that is empty.|Do not think. Feel...|Now, close your eyes...|",
    0x06FD5A: "Those do not seem to be the right words.", 0x06FDA8: "Those do not seem to be the right words.",
    0x06FD77: "It is a stone.|It does not seem to be|a stone with a will.",
    0x06FDC5: "I... I'm so scared...|M... my legs gave out on me...|",
    0x06FDE1: "Hand over {05C06B}?",
    0x06FDEE: "You gave up {05C06B}.|",
    0x06FE00: "I'm... so sorry...|Well then, I'll be going on ahead...|",
    0x06FE1D: "Did Ulysses make it home safely?|Let's visit Valhalla later and see.|",
    # the lands beyond: the questions put to the twins
    0x064652: "Passion...|The purer it is, the stronger a power it becomes.|But the purer it is...|"
              "The more brittle, and the weaker, it is.|",
    0x0646DF: "Passion...|It is a strong feeling, and it has power.|Even if it should head the wrong way...|"
              "No one can stop a burning heart.|",
    0x064ED8: "'I wish for perfect peace.'|That is the model answer. Anyone could give it.|But...|"
              "It is a foolish answer!|Perfect peace...|There can never be such a thing.|"
              "Someone must always lose.|Someone must always endure.|The sparks of conflict are everywhere.|"
              "People cannot all be equal...|Those who rule, and those who are ruled...|Envy... Desire...|"
              "When something, somewhere, is bent out of shape,|those sparks burst into flame.|"
              "And that is how a war begins.|",
    0x065022: "What would you do if someone lay dying before your eyes?|He is beyond saving.|"
              "There is nothing you can do for him.|'It hurts... Please, end it...'|He wishes for death.|"
              "Well? What will you do?|Will you finish him?|Or will you do nothing at all?|"
              "Is it cold to finish him, and kind to do nothing?|Or is it the other way around?|A cold heart...|"
              "Think about what that truly means!|",
    0x0650FD: "A cold heart...|Think about what that truly means!|",
    0x065C93: "Tell me, you two...|Do you ever feel that you can't trust anything?|"
              "Do you ever feel that nothing matters any more?|"
              "That you want to cut every tie to everyone, and run...|That you want to throw it all away, and run...|"
              "Do you ever feel like that?|...That's just fine.|In the end, everyone dies alone.|"
              "What does anything matter, apart from yourself?|Go on, smash it...|Smash it all!|",
    0x065D69: "In the end, everyone dies alone.|What does anything matter, apart from yourself?|"
              "Go on, smash it...|Smash it all!|",
    0x0664C6: "Have you ever thought about it?|Have you ever thought about why you live?|"
              "Is it to carry something on?|Is it to leave your name behind?|Is it to leave things behind?|"
              "Is it to leave children behind?|Or is it to enjoy life itself?|"
              "You may live a quiet and humble life.|You may rule over tens of thousands,|and build a mighty castle.|"
              "You may even be a villain|who seeks to destroy the world.|One day, you will die.|"
              "Yes... Death!|Death comes to all alike, one day.|Before death, everyone is equal.|"
              "Put another way, once you are dead,|everything loses its meaning...|"
              "What is it that you live for?|",
    0x066630: "What is it that you live for?|",
    0x083CD3: "To live is to choose, again and again.|And a few of those choices will be great ones.|"
              "If you should choose wrongly...|What will you do?|"
              "And if that mistake could destroy the world...|......|What will you do?|",
    0x083DAF: "Can you trust yourself?|Can you say that your ideas are always right?|That you are never mistaken?|"
              "Ideas change with the time and the place,|and even with your mood.|"
              "Tomorrow, you will not think as you did yesterday.|Can you trust such a self?|"
              "Then how could you ever trust the ideas of others!|",
    **dict.fromkeys((0x06474F, 0x065124, 0x065DAF, 0x066648, 0x083E79),
                    "You have already touched the past of this place.|Come, let us go back.|"),
    # Dhaos
    0x066CE8: "...So you have come, my people.|",
    0x066CF8: "Do not be alarmed...|people of Derris Kharlan.|I know you at a glance.|Dios... Meltia...|"
              "I no longer have a body.|What you see now is only an illusion.|"
              "Even these words of mine may be an illusion...|Dios... Meltia...|......|"
              "If you would set right|the mistakes of your past selves...|Then I shall lend you my aid!|",
    0x066DDC: "If anything in this world can be called evil...|It is the human heart.|"
              "And the most fearsome thing of all,|the enemy that you must defeat...|It is your own heart...|",
    0x066E38: "I do not believe that what you did can ever be undone.|My star, Derris Kharlan,|"
              "came to the brink of ruin.|And I... by my own anger, hatred and pride...|Yes...|"
              "I was defeated by my own heart, and I perished.|That is a fact, carved into history.|"
              "Even if you go back in time,|it can never be changed.|......|"
              "If anything in this world can be called evil...|It is the human heart.|"
              "And the most fearsome thing of all,|the enemy that you must defeat...|It is your own heart.|"
              "You two...|You now face the hearts|that were parted from your own.|But do not seek to erase them.|"
              "Accept that they too are you, and master them.|Joy... sorrow... anger...|"
              "There is meaning in every feeling.|Yes, even in a heart full of hatred.|"
              "Now, go...|Go and overcome your own past!|",
    0x067032: "I see. So you have overcome your own past.|"
              "Everyone has a past they wish to redo, or to erase.|But no one can ever live it again.|"
              "Perhaps that is why we struggle,|and treasure every moment.|",
    0x0670A3: "You two...|You now face the hearts|that were parted from your own.|But do not seek to erase them.|"
              "Accept that they too are you, and master them.|Joy... sorrow... anger...|"
              "There is meaning in every feeling.|Yes, even in a heart full of hatred.|"
              "Now, go...|Go and overcome your own past!|",
    0x06721F: "Ugh... gah...|Am I to die...?|The future of my one billion people...|is now lost...|",
    0x06725D: "Please, tell us...|What was it that you were fighting for?|",
    0x067283: "There is no meaning in that now...|",
    0x067299: "Even so...|We want to know the truth.|",
    0x0672B3: "......|Very well...|I shall tell you...|what it was that I sought...|",
    # the Chaos Cave
    0x06995F: "You fools!|Trying to look like good little kids, are you?|",
    0x069979: "Ha ha ha!|What are you so surprised about?|WE are the real you!|You fakes!|We'll wipe you out!|",
    0x0699E8: "All of a sudden, a strong light surrounded you!|{04D9} and the others were fully healed.|",
    0x069A15: "The source of our own star's mana...|We let it wither. We killed the Great Tree Kharlan...|"
              "And that means you're just as guilty!|Don't think that you alone get to be the good ones!|",
    0x069A7F: "Ugh... ughhh...|So you mean to defy cause and effect?|You went and beat your own past selves...|"
              "Meddle with who you were,|and you make a contradiction.|"
              "Didn't you hear that from old Maxwell?|Now your very existence will be denied!|"
              "Now there's no place left for you.|Not anywhere in the flow of time!|You really are... such fools...|",
    0x069B68: "You have become one with your dark selves once more.|",
    0x069B86: "{04D9}...|{04DA}...|",
    0x069B9F: "{04D9}...|{04DA}...|This is the final judgment.|Use all of your strength,|"
              "and carve out a fate of your own.|",
    0x069BE1: "Norn fully healed the two of you.|",
    0x069C02: "People are made to make mistakes.|That is their destiny.|"
              "What matters is whether or not they can set them right.|Now, let us go.|",
    0x069CA6: "If there is evil in this world,|it lies in the hearts of mankind.|",
    0x069CC1: "You who bear a deep sin...|Know the hearts of people.|Grant the wishes of 20 people.|",
    0x065E2C: "You who bear a deep sin...|Know the hearts of people.|Grant the wishes of 12 people.|",
    0x066696: "You who bear a deep sin...|Know the hearts of people.|Grant the wishes of 14 people.|",
    0x067181: "You who bear a deep sin...|Know the hearts of people.|Grant the wishes of 16 people.|",
    0x069D2E: "You who bear a deep sin...|Know the hearts of people.|...Now, begone.|",
    0x069D59: "Beyond this point lies a sealed world!|I am Druaga!|I await you at the top of the tower!|",
    0x069D8B: "It looks like rock... or perhaps like glass...|The surface is as smooth as a mirror.",
    # Dios and Meltia
    0x0A1F98: "Meltia Bandi. Age 27. A scientist.|The subject of her research was known as magitech.|"
              "It was neither magic nor science.|And yet...|It was both magic and science.|"
              "A new power that drew upon mana...|",
    0x0A2014: "Dr. Bandi!|The readings are far higher than we expected!|What a magnificent blue light...|"
              "But, Doctor...|A power as great as this...|Is it something that people should ever hold?|",
    0x0A207E: "It happens to every scientist.|There are times when you can see nothing|but your research.|"
              "You gain something from it, of course.|But that 'result' is not the goal.|"
              "It is the research itself that has meaning.|There are times|when curiosity wins over everything.|"
              "No matter what that research...|may lead to in the end.|",
    0x0A213D: "...Yes.|",
    0x0A2144: "It is true that we...|What is it? How far does it go?|What lies waiting beyond?|"
              "We want to know more, and more, and more...|We set foot in a swamp called curiosity.|"
              "And perhaps we are already caught in it.|I may be wrong to say this, but...|I have a feeling...|"
              "that it will lead us to ruin.|",
    0x0A2209: "Dios Bandi. Age 27. A soldier.|......|That war...|"
              "There was nothing special about that war.|A conflict between two peoples in some far region...|"
              "Palace Sedam and Palace Gudora.|Two neighbors with much the same name...|"
              "It was no more than a quarrel between them.|",
    0x0A22A6: "General Bandi.|The war is not going well.|The forces of Palace Sedam|are far greater than our own.|",
    0x0A22F6: "Hmph!|...Dios.|Did you come here to tell me something so obvious?|If you have time for that...|"
              "Tell Meltia to hurry and finish it!|The trump card she is developing for us...|",
    0x0A2368: "That is not all.|Dhaos has sent us an envoy.|"
              "'The damage has spread to your neighbors,|and even to civilians.|"
              "Palace Gudora and Palace Sedam...|I warn you both to stop this fighting at once.'|",
    0x0A23E7: "...Ridiculous!|Kill the envoy, and send back the body!|",
    0x0A23FE: "But... General.|I do not think it wise to defy that great nation.|If it wished to,|"
              "it could wipe out both Palace Gudora and Palace Sedam.|",
    0x0A2464: "Dios!|Listen to me.|The two of you died once already.|"
              "You were little children.|Who do you think took you in and saved you!?|Dios...|"
              "Then those lives of yours belong to our country!|",
    0x0A24DE: "General Bandi...|Our country has now lost|eight out of every ten of its people...|"
              "and nearly all of its troops.|Please give us your next...|No... your final decision...|",
    0x0A253F: "For the defeated... there is no future!|Palace Sedam intends to slaughter us all.|...Dios.|"
              "As your commander...|And as your father...|This is the last order I shall ever give you...|",
    0x0A25B6: "I see... So it is over.|The war came to an end|before our nation had to step in.|"
              "We should call that fortunate.|In any case, bring things under control...|"
              "And make haste to rescue|the civilians who are left!|",
    0x0A262C: "Meltia!|",
    0x0A2634: "Dios...|What was I... doing it... for...|I don't... know any more...|(sob)...|",
    0x0A2666: "This country... is finished.|......|The last order I was given...|"
              "I shall load it with a bullet called hatred...|and shoot them down!|",
    0x0A26C8: "SYSTEM CHECK.|",
    0x0A26F7: "The system... is still alive.|Is this a miracle...?|Or is it the work of the devil?|......|"
              "TARGET CHECK, OVER...|",
    0x0A275E: "SORCERY ENERGY DENSITY,|ELEVEN NINES...|",
    0x0A27C0: "LASER OPERATION,|SYSTEM ALL CLEAR...|",
    0x0A2808: "AT THE READY...|",
    0x0A2827: "Burn!!!|",
    0x0A2830: "......|The blue light that must never shine...|It was the light of ruin.|"
              "The magitech weapon did not tell friend from foe...|"
              "It did not tell soldiers from civilians...|"
              "It wiped more than 150,000 people from the world.|The blue light that must never shine...|"
              "It was the light of hatred...|",
    0x0A28E0: "The mana...|The mana... is fading away...|",
    0x0A28FB: "......|I...|What have I...|",
    0x0A2914: "How can this be...|The Great Tree Kharlan... is withering...|",
    0x0A2936: "I am Norn.|The World Tree, which you call the Great Tree Kharlan...|I am its guardian.|"
              "The life of the Great Tree Kharlan|is about to run out.|Mana is about to be lost...|"
              "The two of you must be punished.|I shall now turn back your time,|and make you children again.|"
              "Then I shall send you to a different time and place...|You will lose all of your memories.|"
              "And you will live your lives again from the start.|There, I shall judge you.|"
              "Is your true nature 'evil', or is it not?|If you should ever...|make the same mistake again...|"
              "Then, at that time,|I shall end your lives.",
    0x0A2AB1: "So they chose death for all,|along with their own ruin...|What have they done...|"
              "A world that has lost its mana...|For my star, that means death.|I shall now...|"
              "leap to a distant place,|in search of the Great Tree Kharlan.|"
              "The tree will bear the Great Harvest...|It is the hope|that will bring new life to my star.|"
              "I must make haste...|before all is lost...",
    0x0A2B98: "I have found it...|The Great Tree Kharlan...|But... what fools they are...|"
              "Here, too, magitech is eating away at the world.|Unless it is filled with the power of mana...|"
              "The Great Harvest will never be born.|",
    0x0A2C17: "'Their hearts are bound to magitech.|Whatever you say to them... it is useless!'|"
              "'They would not even talk with me.'|'Then break it... Simply destroy it all.'|",
    0x0A2C7B: "For the one billion people of my star...|I must obtain the Great Harvest.|"
              "Yes, no matter what means I must use!|",
    0x0A2CCD: "'Then break it... Simply destroy it all...'|'Destroy magitech...'|"
              "'And wipe out every last soul who has a hand in it...'|",
    0x0A2D1E: "Whose... voice is that?|No, I know who it is...|It is another me...|The voice within me...|"
              "The voice of the devil who lurks inside me...|",
    # Arcana Cards, doors, signs and prompts that every dungeon repeats
    0x064690: "Got an Arcana Card!|Arcana 2: The High Priestess|",
    0x064FD5: "Got an Arcana Card!|Arcana 5: The Pope|", 0x065C3F: "Got an Arcana Card!|Arcana 12: The Hanged Man|",
    0x06647B: "Got an Arcana Card!|Arcana 13: Death|", 0x06700D: "Got an Arcana Card!|Arcana 17: The Star|",
    0x06CC2E: "Got an Arcana Card!|Arcana 7: The Chariot|", 0x06D768: "Got an Arcana Card!|Arcana 14: Temperance|",
    0x06E610: "Got an Arcana Card!|Arcana 15: The Devil|", 0x06FCE2: "Got an Arcana Card!|Arcana 21: The World|",
    0x071293: "Got an Arcana Card!|Arcana 9: The Hermit|", 0x072158: "Got an Arcana Card!|Arcana 19: The Sun|",
    0x073838: "Got an Arcana Card!|Arcana 18: The Moon|", 0x07BDDA: "Got an Arcana Card!|Arcana 6: The Lovers|",
    0x083D62: "Got an Arcana Card!|Arcana 10: Fortune|", 0x087E8D: "Got an Arcana Card!|Arcana 8: Justice|",
    0x0ABE09: "Got an Arcana Card!|Arcana 11: Strength|",
    0x0841CB: "Got the password to a dungeon!", 0x086391: "Got the key to a dungeon!",
    **dict.fromkeys((0x0641A5, 0x064809, 0x0651BE, 0x065E72, 0x0666DD, 0x0671C8, 0x069D08, 0x06CCB0, 0x06FD6A, 0x06FDB8,
                     0x071334, 0x072238, 0x073647, 0x073964, 0x07BA8B, 0x07BE58, 0x083F44), "The door opened."),
    **dict.fromkeys((0x06445D, 0x0647B5, 0x06516A, 0x065E1E, 0x066688, 0x067173, 0x069DBB, 0x06CCD9, 0x06D81F, 0x06EFDE,
                     0x06FD9A, 0x071341, 0x0721EB, 0x07390B, 0x07BA3A, 0x07BE65, 0x083EF0, 0x087ECE, 0x098E5B, 0x0ABE89),
                    "The door is shut."),
    **dict.fromkeys((0x0647F2, 0x0651A7, 0x065E5B, 0x0666C6, 0x0671B1, 0x069CF1, 0x07394D, 0x083F2D,
                     0x064816, 0x0651CB, 0x065E7F, 0x0666EA, 0x0671D5, 0x069D15, 0x083F51), "Requests solved: {06E806}.|"),
    **dict.fromkeys((0x064010, 0x0646B6, 0x064FF9, 0x065C6A, 0x06649D, 0x066CBF, 0x0699BF, 0x06CB03, 0x06D698, 0x06E49D,
                     0x06FBA2, 0x070E93, 0x072051, 0x07369E, 0x074321, 0x07747D, 0x0781FC, 0x07AD57, 0x07BBAC, 0x08007B,
                     0x083D86, 0x08405F, 0x085D9D, 0x087D4E, 0x0880CB, 0x08E8FB, 0x0900AD, 0x09BB39, 0x09CB4F, 0x0ABD1D),
                    "{03D9}Open the save menu?"),
    **dict.fromkeys((0x0646C8, 0x06500B, 0x065C7C, 0x0664AF, 0x066CD1, 0x0699D1, 0x06CB15, 0x06D6AA, 0x06E4AF, 0x06FBB4,
                     0x070EA5, 0x072063, 0x0736B0, 0x07748F, 0x07AD69, 0x07BBBE, 0x083D98, 0x087D60, 0x0ABD2F),
                    "{03D9}Leave the dungeon?"),
    **dict.fromkeys((0x064624, 0x064EAB, 0x065BD4, 0x0663E0, 0x066C91, 0x069941, 0x06CA6F, 0x06D453, 0x06E475, 0x06FAAE,
                     0x070E6E, 0x07202B, 0x073620, 0x077455, 0x07BB87, 0x083CA5, 0x087D27, 0x0ABCF5),
                    "{03D9}Changing Room"),
    **dict.fromkeys((0x06462C, 0x064EB3, 0x065BDC, 0x0663E8, 0x066C99, 0x06CA77, 0x06D45B, 0x06E47D, 0x06FAED, 0x070E76,
                     0x072033, 0x073628, 0x07745D, 0x07BB8F, 0x083CAD, 0x087D2F, 0x0ABCFD), "{03D9}Rest Area"),
    0x0645F6: "{03D9}Muspelheim, land of fire:{01}Entrance",
    0x06460C: "{03D9}Muspelheim, land of fire:{01}Preparation room",
    0x064636: "{03D9}Muspelheim, land of fire:{01}Final floor",
    0x064E7F: "{03D9}Niflheim, land of ice:{01}Entrance",
    0x064E94: "{03D9}Niflheim, land of ice:{01}Preparation room",
    0x064EBD: "{03D9}Niflheim, land of ice:{01}Final floor",
    0x065BA6: "{03D9}Nidavellir, land of dwarves:{01}Entrance",
    0x065BE6: "{03D9}Nidavellir, land of dwarves:{01}Final floor",
    0x0663C0: "{03D9}Hel, land of the dead:{01}Entrance",
    0x0663CF: "{03D9}Hel, land of the dead:{01}Preparation room",
    0x0663F2: "{03D9}Hel, land of the dead:{01}Final floor",
    0x066C63: "{03D9}Bifrost, rainbow bridge:{01}Entrance",
    0x066C79: "{03D9}Bifrost, rainbow bridge:{01}Preparation room",
    0x066CA3: "{03D9}Bifrost, rainbow bridge:{01}Final floor",
    0x06CA42: "{03D9}Thunder Cave:{01}Entrance", 0x06CA5D: "{03D9}Thunder Cave:{01}Preparation room",
    0x06CA81: "{03D9}Thunder Cave:{01}Final floor",
    0x06D433: "{03D9}Shadow Cave:{01}Entrance", 0x06D442: "{03D9}Shadow Cave:{01}Preparation room",
    0x06D465: "{03D9}Shadow Cave:{01}Final floor",
    0x06E453: "{03D9}Demon Lord's Cave:{01}Entrance", 0x06E463: "{03D9}Demon Lord's Cave:{01}Preparation room",
    0x06E487: "{03D9}Demon Lord's Cave:{01}Final floor",
    0x06FA8E: "{03D9}Spirit Forest:{01}Entrance", 0x06FA9D: "{03D9}Spirit Forest:{01}Preparation room",
    0x06FAF7: "{03D9}Spirit Forest:{01}Final floor",
    0x070E52: "{03D9}Mystic Tower:{01}Entrance", 0x070E5F: "{03D9}Mystic Tower:{01}Preparation room",
    0x070E80: "{03D9}Mystic Tower:{01}Final floor",
    0x07200D: "{03D9}Ancient Ruins:{01}Entrance", 0x07201B: "{03D9}Ancient Ruins:{01}Preparation room",
    0x07203D: "{03D9}Ancient Ruins:{01}Final floor",
    0x0735F4: "{03D9}Tower of the Zodiac:{01}Entrance", 0x07360F: "{03D9}Tower of the Zodiac:{01}Preparation room",
    0x073632: "{03D9}Tower of the Zodiac:{01}Final floor",
    0x077443: "{03D9}Earth Cave:{01}Preparation room", 0x077467: "{03D9}Earth Cave:{01}Final floor",
    0x07AA1C: "{03D9}Witch Tower:{01}Entrance", 0x07AAF6: "{03D9}Witch Tower:{01}Preparation room",
    0x07AB5A: "{03D9}Witch Tower:{01}Final floor",
    0x07BB6B: "{03D9}Wind Valley:{01}Entrance", 0x07BB78: "{03D9}Wind Valley:{01}Preparation room",
    0x07BB99: "{03D9}Wind Valley:{01}Final floor",
    0x087D07: "{03D9}Water Cave:{01}Entrance",
    0x087D16: "{03D9}Water Cave:{01}Preparation room", 0x087D39: "{03D9}Water Cave:{01}Final floor",
    0x0ABCD3: "{03D9}Fire Cave:{01}Entrance", 0x0ABCE3: "{03D9}Fire Cave:{01}Preparation room",
    0x0ABD07: "{03D9}Fire Cave:{01}Final floor",
    0x081204: "Water Cave|", 0x08120D: "Earth Cave|", 0x081217: "Mystic Tower|", 0x08121E: "Devil's Tower|",
    0x081225: "Ancient Ruins|", 0x08122D: "Tower of the Zodiac|", 0x081236: "Thunder Cave|",
    0x081240: "Shadow Cave|", 0x081249: "Demon Lord's Cave|", 0x081253: "Spirit Forest|",
    # the merchant's end keeps both of the places where the game inserts his name
    0x06EF1D: "{04C007}'s life came to an end|just one year later.|"
              "To the very last, he saved, and saved, and saved...|And then {04C007} died.|"
              "No one knows what became of all that money...|",
    # home scenes: the children ask, the parent answers, and the answer shapes their personality
    0x0A0001: "{04D9} came over to talk to you.|",       # the scene opens after the bank id byte at 0A0000
    **dict.fromkeys((0x0A01DC, 0x0A043D, 0x0A0797, 0x0A0ADB, 0x0A0BDA, 0x0A0E17, 0x0A10A1, 0x0A14AF, 0x0A16F1),
                    "{04D9} came over to talk to you.|"),
    **dict.fromkeys((0x0A0086, 0x0A0301), "{04DA} came over to talk to you.|"),
    0x0A0013: "Do you believe in fate?|",
    0x0A0023: "{03D9}1: I do  2: I don't{01}3: Only in the good parts",
    0x0A0042: "Huh...|It's kinda mysterious, isn't it?|",
    0x0A0057: "So you gotta make your own way, all by yourself!|",
    0x0A006C: "Yeah! That's not a bad way to look at it.|",
    0x0A0098: "What sort of person is Arche?|",
    0x0A00A8: "{03D9}1: She's one of the Time Warriors, and a great mage.|"
              "2: She's just as you saw her, {04DA}: a jolly little witch.|",
    0x0A00E7: "{03D9}1: She's one of the Time Warriors, and a great mage.|"
              "2: She's just as you saw her, {04DA}: a jolly little witch.|",
    0x0A0125: "3: A long lived little half elf...|who's really quite an old lady!|",
    0x0A0147: "{03D9}1: Great mage  2: Jolly witch{01}3: Long lived lady",
    0x0A0162: "So she's an amazing person...|But she's so easy to talk to!|",
    0x0A017D: "She went easy on us,|but I could feel how strong her magic was.|She must be an amazing person...|",
    0x0A01AD: "Arche is a half elf?|I've heard of them in stories,|but I'd never met one before!|",
    0x0A01EE: "Freedom...|What does it really mean?|",
    0x0A0208: "{03D9}1: Not being swept along by others.|It means standing by what you believe in.|",
    0x0A022C: "{03D9}2: Never being too sure of one answer.|It means keeping an open mind.|"
              "3: Taking life at your own pace.|",
    0x0A0265: "{03D9}2: Never being too sure of one answer.|It means keeping an open mind.|"
              "3: Taking life at your own pace.|",
    0x0A029D: "{03D9}4: Freedom means you make your own decisions.|And so, you answer for them yourself.|",
    0x0A02C0: "{03D9}1: Beliefs  2: Open mind{01}3: Own pace  4: Own duty",
    0x0A02E4: "Freedom, huh...|So it's not the same as being selfish.|",
    0x0A0313: "When we change costumes, we turn into all kinds of things.|What do you think of that?|",
    0x0A033F: "{03D9}1: I envy you that power.|I'd like to have it, too.|"
              "2: Let's put that power to good use for other people.|"
              "3: Whatever you turn into, {04DA},|you two are still my dear children.|",
    0x0A0396: "{03D9}1: I envy you that power.|I'd like to have it, too.|"
              "2: Let's put that power to good use for other people.|"
              "3: Whatever you turn into, {04DA},|you two are still my dear children.|",
    0x0A03EE: "{03D9}1: I envy you  2: Help others{01}3: Still my dear children",
    0x0A0410: "I wonder...|",
    0x0A041B: "Yes!|I'd love it if we could help everyone...|",
    0x0A0430: "...Thank you...|",
    0x0A0514: "{04DA} is doing some exercises.|Hup! Hup! Hup!|Ho! Hey! Hyah!|",
    0x0A0542: "{03D9}1: 'So full of energy! That's good.'|You watch her with a smile.|"
              "2: 'Is that a beauty exercise?'|You ask her about it.|"
              "3: 'Be quiet!'|You scold her.|",
    0x0A0598: "{03D9}1: Good energy  2: Exercise?{01}3: Stop that!",
    0x0A05B4: "Hup! Hup! Hup!|",
    0x0A05C4: "Oh no, you saw me...|I'm sorry for being so noisy...|",
    0x0A05DF: "Yes! I'm sorry...|",
    0x0A05ED: "{04D9} is in trouble.|My clothes are soaking wet!|",
    0x0A0607: "{03D9}1: So full of energy! That's good.|2: Hurry up and get changed.|"
              "3: How did that happen?|4: That was very naughty!|",
    0x0A0642: "{03D9}1: So full of energy! That's good.|2: Hurry up and get changed.|"
              "3: How did that happen?|4: Honestly! That was very naughty!|",
    0x0A067F: "{03D9}1: Energy  2: Get changed{01}3: Ask why  4: Scold him",
    0x0A06A1: "Sorry...|I'll wash them myself.|",
    0x0A06BC: "{04DA} is looking in the mirror.|Why not say something to her?|",
    0x0A06DD: "{03D9}1: It's important to look neat.|2: You're cute, {04DA}!|3: Always looking in that mirror...|",
    0x0A070D: "{03D9}1: It's important to look neat.|2: You're cute, {04DA}!|3: Is something bothering you?|",
    0x0A073E: "{03D9}1: Look neat  2: You're cute{01}3: Is something wrong?",
    0x0A0760: "My hair just won't stay in place...|",
    0x0A0772: "Huh? What did you say?|",
    0x0A077F: "If only it were... a little more...|",
    0x0A07A9: "What should I do when I just can't say thank you?|",
    **dict.fromkeys((0x0A07C2, 0x0A0820),
                    "{03D9}1: Words of thanks are important. Be brave!|"
                    "2: If you don't really feel it,|then there's no need to say it.|"
                    "3: Show them how you feel|with a smile, not with words.|"),
    0x0A0880: "{03D9}1: Be brave  2: No need to{01}3: A smile beats words",
    0x0A08A0: "Tha... thank you!|",
    0x0A08AE: "Is that really OK...?|",
    0x0A08BC: "Heh heh... Like this?|",
    0x0A08C7: "{04DA} came over to talk to you.|I don't want people to dislike me,|so I can't say what I really think...|"
              "Sometimes I only say things that are safe to say...|",
    **dict.fromkeys((0x0A0914, 0x0A098B),
                    "{03D9}1: That's one way to get along in life.|"
                    "2: If it bothers you,|you should say what you really think.|"
                    "3: Isn't that a lie, both to you and to them?|"
                    "4: It happens to everyone.|You're a kind girl, {04DA}.|"),
    0x0A09FE: "{03D9}1: Get along  2: Speak up{01}3: It's a lie  4: You're kind",
    0x0A0A22: "I want to get along with everybody, if I can...|I don't want them to dislike me...|",
    0x0A0A4C: "If you really care about someone...|Sometimes you have to tell them hard things, too...|",
    0x0A0A82: "......|I didn't mean it that way...|",
    0x0A0A97: "I want to get along with everybody, if I can...|I don't want them to dislike me...|"
              "But... that isn't the same as being kind...|",
    0x0A0AED: "What does an adventurer need?|",
    0x0A0B06: "{03D9}1: A sharp mind  2: A strong body|3: Good luck  4: Plenty of money|",
    0x0A0B52: "Man, I wanna be one...|",
    0x0A0B60: "{04DA} came over to talk to you.|What does a scholar need?|",
    0x0A0B86: "{03D9}1: A sharp mind  2: Curiosity|3: Patience  4: Money, of course|",
    0x0A0BAC: "{03D9}1: A sharp mind  2: Curiosity{01}3: Patience  4: Money",
    0x0A0BCF: "I'd love to be one...|",
    0x0A0BEC: "I broke a flowerpot...|The one with the flowers {04DA} was growing...|",
    0x0A0C0C: "{03D9}1: You should tell her you're truly sorry.|I'm sure she'll understand.|"
              "2: Go and buy another one just like it,|and put it back where it was.|"
              "3: She's sure to cry, so let's blame it on {04DB}.|"
              "4: Why don't we see|if we can fix it together?|",
    0x0A0C8A: "{03D9}1: You should tell her you're truly sorry.|I'm sure she'll understand.|"
              "2: Go and buy another one just like it,|and put it back where it was.|"
              "3: She's sure to cry, so why not blame it on {04DB}?|"
              "4: Why don't we see|if we can fix it together?|",
    0x0A0D09: "{03D9}1: Say sorry  2: Replace it{01}3: Play dumb  4: Fix it",
    0x0A0D2D: "Yeah, you're right! Thanks!|I'm gonna go say sorry!|",
    0x0A0D4A: "But I can't buy back|how {04DA} feels...|",
    0x0A0D64: "......|I think that's... awful...|",
    0x0A0D7A: "All right!|I'm gonna give it a try!|",
    0x0A0D92: "{04DA} came over to talk to you.|Which of these is the worst thing to do?|",
    0x0A0DB4: "{03D9}1: Breaking a promise|2: Telling a lie|3: Speaking ill of others|4: Giving away a secret|",
    0x0A0DEA: "{03D9}1: Break promise  2: Lie{01}3: Speak ill  4: Tell secrets",
    0x0A0E0E: "I see.|",
    0x0A0E29: "How do I get to be a strong person?|",
    0x0A0E44: "{03D9}1: Train your body!|2: Use the people who are strong.|3: What matters is a strong heart.|",
    0x0A0E77: "{03D9}1: Train your body!|2: Use the people who are strong.|3: What matters is a strong heart.|",
    0x0A0EAC: "{03D9}1: Train  2: Use others{01}3: A strong heart, rather",
    0x0A0ECB: "Got it. That's easy to understand!|",
    0x0A0EDA: "Huh, so that works, too...|",
    0x0A0EE9: "Yeah, you're right!|There's more to being strong than muscle.|",
    0x0A0F07: "Being strong... It's kinda tricky.|",
    0x0A0F16: "{04DA} came over to talk to you.|When someone gives their all to something,|what do you think of them?|",
    0x0A0F44: "{03D9}1: I hope they do well.|It makes me want to cheer for them.|"
              "2: However hard they try,|it's no good without results.|"
              "3: I like to see someone try hard!|I might even fall for them.|"
              "4: It stirs me up.|I feel I have to do something, too.|",
    0x0A0FBD: "{03D9}1: I hope they do well.|It makes me want to cheer for them.|"
              "2: However hard they try,|it's no good without results.|"
              "3: How lovely, to try so hard!|I might just fall for them!|"
              "4: It stirs me up.|I feel I have to do something, too.|",
    0x0A1036: "{03D9}1: Cheer  2: Only results{01}3: Fall for them  4: Me, too!",
    0x0A1059: "It really moves you, doesn't it!|",
    0x0A1064: "I think that trying hard means something, all by itself...|",
    0x0A1084: "Yes! Isn't it lovely...!|",
    0x0A1093: "I'll do my best, too!|",
    0x0A10B3: "Say you're walking along, and there's a fork in the road.|What do you do?|",
    0x0A10D2: "{03D9}1: Take the wider road.|2: Go straight on!|3: Drop a stick and see which way it falls.|"
              "4: Maybe turn back...|",
    0x0A110B: "{03D9}1: Wider road  2: Straight{01}3: Drop a stick  4: Turn back",
    0x0A112C: "Guess everybody's different.|",
    0x0A1139: "{04DA} came over to talk to you.|What should I do|when it looks like I can't keep a promise?|",
    0x0A1169: "{03D9}1: Once you've made a promise,|you must keep it, whatever happens.|"
              "2: Everyone breaks a promise sometimes.|Don't let it bother you.|"
              "3: If you can't keep it, you should say sorry early.|"
              "4: If you can't keep a promise,|don't make it in the first place.|",
    0x0A11EC: "{03D9}1: Once you've made a promise,|you must keep it, whatever happens.|"
              "2: Everyone breaks a promise sometimes.|Don't let it bother you.|"
              "3: If you can't keep it, you should say sorry early.|"
              "4: If you can't keep a promise,|don't make it in the first place.|",
    0x0A1271: "{03D9}1: Keep it  2: Don't worry{01}3: Say sorry  4: No promises",
    0x0A1294: "I think so too, but...|",
    0x0A12A2: "Huh?|Is that really OK...?|",
    0x0A12B3: "Yes. It's not good to keep quiet about it...|",
    0x0A12C9: "I see...|That's just how it is...|",
    0x0A12DD: "Let's give {04D9} a present.|",
    0x0A12F4: "{03D9}1: Make up wonderful stories! A writing set.|"
              "2: Build the things around you yourself! A tool kit.|"
              "3: Paint whatever is in your heart! A paint set.|"
              "4: Make lots of tasty things! A cooking set.|",
    0x0A1376: "{03D9}1: Writing  2: Tools{01}3: Paints  4: Cooking",
    0x0A1396: "Thanks!|I'll take good care of it!|",
    0x0A13A9: "{04DA} came over to talk to you.|I tried cooking something.|",
    0x0A13CA: "{03D9}1: Ah, I was just feeling hungry!|2: What did you make?|3: Is that safe to eat?|"
              "4: Let's all eat it together!|",
    0x0A1408: "{03D9}1: Yay, I'm so hungry!|2: I wonder what you made?|3: Is that safe to eat?|"
              "4: Let's all eat it together!|",
    0x0A1448: "{03D9}1: Eat it  2: What is it?{01}3: Is it safe?  4: Together",
    0x0A146C: "Help yourself! There's plenty!|",
    0x0A1479: "Ummm, well, this is...|",
    0x0A1488: "It's safe... I think...|",
    0x0A1499: "OK!|I'll go and call {04D9} and {04DB}!|",
    0x0A14C1: "You know how you can have a really good friend...|"
              "But don't you sometimes find them kinda annoying?|",
    0x0A14ED: "{03D9}1: You mustn't say things like that.|"
              "2: When you feel that way,|why not stay apart for a while?|"
              "3: Why don't you try making some new friends?|"
              "4: In the end, everyone is alone.|You don't need friends.|",
    0x0A1557: "{03D9}1: Don't say it  2: Stay apart{01}3: New friends  4: No need",
    0x0A157B: "Yeah, you're right!|Friends are important!|",
    0x0A1591: "Some feelings you only understand|once you've been apart.|",
    0x0A15AC: "I guess it's important to have all kinds of friends, too.|",
    0x0A15C7: "Huh...|",
    0x0A15CD: "{04DA} hasn't finished her meal.|It seems that she is on a diet.|",
    0x0A15F7: "{03D9}1: 'You mustn't leave your food!'|You tell her off.|"
              "2: It would be a waste,|so you eat the rest for her.|"
              "3: It can't be helped.|Every girl dreams of being slim.|"
              "4: You make her eat, for her health.|Being plump is better, if anything.|",
    0x0A167B: "{03D9}1: Finish it  2: Eat it for her{01}3: Let her be  4: Plump",
    0x0A169F: "You're right...|I shouldn't waste food...|",
    0x0A16BA: "Oh, dear...|",
    0x0A16C2: "I just want to be pretty...|",
    0x0A16D1: "You know, plump people...|They're so cheerful and charming!|",
    0x0A1703: "If you could be born again, what would you want to be?|1: I'd want to be myself once more.|",
    0x0A1736: "2: Once you're dead, that's it.|No one is ever born again.|"
              "3: Next time, I'd like to be born a woman.|",
    0x0A176B: "2: Once you're dead, that's it.|No one is ever born again.|"
              "3: Next time, I'd like to be born a man.|",
    0x0A17A0: "{03D9}1: Myself  2: Dead is dead{01}3: Swap man and woman",
    0x0A17C0: "I hope I can live so I'd feel that way, too...|",
    0x0A17DA: "Oh... I see...|",
    0x0A17E4: "Yeah, everybody thinks about that sometimes.|",
    0x0A17FB: "{04DA} came over to talk to you.|There's something I'd like you to buy me...|",
    0x0A181E: "{03D9}1: You'll buy it as a reward|if she helps around the house.|"
              "2: You won't buy it for now,|so that she learns patience.|"
              "3: You'll ask what she wants,|and then think it over carefully.|"
              "4: If she really wants it,|she should pay for some of it herself.|",
    0x0A189E: "{03D9}1: Help out  2: Be patient{01}3: Think it over  4: Chip in",
    0x0A18C0: "OK!|",
    0x0A18C6: "All right...|",
    0x0A18D1: "Well, actually...|",
    0x0A18D9: "OK.|Well, actually...|",
    0x0A18E5: "{04D9} is not saying a word.|What could be the matter?|",
    0x0A18FF: "{03D9}1: Everyone wants to be alone sometimes. Leave him be.|"
              "2: Maybe something is troubling him.|You go and talk to him.|"
              "3: Maybe he isn't feeling well.|You ask him about it.|"
              "4: Maybe he's hiding something...|",
    0x0A1979: "{03D9}1: Everyone wants to be alone sometimes. Leave him be.|"
              "2: Maybe something is troubling him.|You go and talk to him.|"
              "3: Maybe he isn't feeling well.|You ask him about it.|"
              "4: Maybe he's hiding something...|",
    0x0A19FB: "{03D9}1: Leave him be  2: Talk{01}3: Is he sick?  4: A secret",
    0x0A1A1F: "......|",
    0x0A1A27: "{04DA} came over to talk to you.|What is the one thing that people must never lose?|",
    0x0A1A54: "{03D9}1: Courage  2: Dreams|3: A sense of justice  4: Love|",
    0x0A1A92: "Yes, you're right!|",
    0x0A1A99: "You taught me so many things. Thank you...|But I think... it's time...|to say goodbye...|",
    0x0A1AC8: "......|",
    0x0A1ADD: "My memories of our time together...|And this very moment...|I don't want to lose them.|",
    # the books, the frog and the furniture at home
    0x09CDDD: "{03D9}Read 'No Need to Buy Weapons or Armor?'",
    0x09CDFC: "This is just between you and me, but...|Weapons and armor come as a set with each costume.|"
              "What a bargain!|So what you put on with the Equip command|is accessories and badges.|"
              "Accessories can raise your attack, defense,|speed and wisdom.|"
              "Badges control how a personality changes.|But not every badge does so...|"
              "The Sky Badge and Flower Badge worn at the start|are only decorations.|"
              "Those two have no effect at all.|Well, they are the children's favorite badges...|"
              "So let us say it is a matter of mood.|Mood is everything.|",
    0x09CF34: "{03D9}Read 'Costumes You Cannot Wear'?",
    0x09CF51: "You may own a costume, and still not be able to wear it.|"
              "First, there are costumes only for boys or only for girls.|"
              "A girl cannot wear a costume made for boys.|What a pity!|"
              "Next, there are advanced costumes.|You must first master the basic costumes behind them.|"
              "And then, there are some that call for life experience.|"
              "For more on that, see the bookshelf|with 'What Is Life Experience?'|"
              "If the costume list says|that life experience is needed,|"
              "you cannot wear it until you have enough.|How very mysterious!|",
    0x09D08A: "{03D9}Read 'What Does It Mean to Master a Costume?'",
    0x09D0AE: "I shall tell this to you, and you alone.|When you wear a costume and fight...|"
              "you earn CP, or Costume Points.|As you gather CP, your skill grows.|"
              "You can then use more skills|while you are wearing that costume.|"
              "When your CP is full, you have mastered it.|Something good is sure to happen.|"
              "How very mysterious!|",
    0x09D172: "{03D9}Read 'What Is Life Experience?'",
    0x09D18B: "Life is full of all kinds of hardships and troubles.|...But never mind that.|"
              "Each time you master a costume,|your life experience goes up.|"
              "At first, you are only a Novice.|Master many costumes, and you will become a Master!|"
              "With more life experience, you learn skills of your own,|"
              "and you can wear advanced costumes.|How very mysterious!|",
    0x09D25E: "{03D9}Read 'What Does Personality Do?'",
    0x09D27D: "First, it decides how well a costume suits you.|"
              "Among all the many costumes,|some have a personality that suits them.|"
              "If yours is the right one when you put it on...|the costume will work better than usual.|"
              "If you see BOOST at the bottom|when you change, you are in luck!|"
              "But if your personality then changes,|the bonus will be lost. Do take care.|"
              "Also, among the requests you take...|some will call for a certain personality.|",
    0x09D393: "How very mysterious!|",
    0x09D3A0: "The personalities of {04D9} and {04DA}|change at the following times.|"
              "First, by how you answer their questions|after you clear a dungeon.|"
              "(This is known as a 'personality event'.)|Next, by the costumes they wear in battle.|"
              "After a battle, they change to match the costume.|"
              "If you fight again and again in the same costume...|"
              "their personality will grow lopsided,|so please be careful.|",
    0x09D465: "A landscape: 'My Hometown', by Ten.|The painter Ten left behind many splendid works.|"
              "Long ago, he was a boy at a shop called Geese Shop.",
    0x09D4B8: "Here are the tools for becoming all sorts of things.",
    0x09D4D6: "It's that familiar old pot.",
    0x09D4FB: "A desk.|Let's study hard.",
    0x09D50F: "It's {04DA}'s favorite teddy bear.",
    0x09D520: "Being clean matters more than being dressed up.",
    0x09D542: "{03D9}Read 'Secrets for Girls'?",
    0x09D555: "Here are the costumes that only girls can wear!|Sorceress, Witch, Goddess,|Shooter, Sniper,|"
              "Dancer, Model, Diva, Priestess...|And so on, and so on.|"
              "Did you think it would tell you|something more... juicy?|How naughty!|",
    0x09D5DD: "{03D9}Read 'Personalities of Girls'?",
    0x09D5F2: "{04DA} has six personality traits in all.|First, there are three that she starts with.|"
              "They are Honest, Playful and Caring.|Then there are three that awaken|under certain conditions.|"
              "They are Allure, Mean and Curious.|The two with the highest numbers|"
              "decide the personality of {04DA}.|{04DA} and {04D9} each have 21 personalities.|",
    0x09D6B7: "{03D9}Read on: 'How Traits Awaken'?",
    0x09D6D4: "The three traits Allure, Mean and Curious|can awaken in two ways.|"
              "First, by mastering a certain costume...|a trait may awaken.|"
              "When this happens, the gauge of that trait|suddenly jumps to 100.|Do not be alarmed.|"
              "For example, say the results after a battle|"
              "tell you that Allure|has awakened in {04DA}...|"
              "The Allure trait of {04DA} is now 100.|"
              "Second, by clearing a certain dungeon...|a trait may awaken.|"
              "When it awakens in this way,|the gauge does not move on its own.|",
    0x09D83D: "{03D9}Read all there is on 'How Personalities Change'?",
    0x09D85D: "You opened the costume case.|You can change costumes here.|{04D9} and {04DA}...|"
              "They cannot use their power|while they are plain Narikiri.|"
              "Put a costume on them,|and they become what they wear.|",
    0x09D8C7: "{04DA} is growing these. What lovely flowers!",
    0x09D8E0: "{04D9} just loves airplanes.",
    0x09D8F2: "{03D9}Read 'Secrets for Boys'?",
    0x09D905: "Here are the costumes that only boys can wear!|Samurai, Sumo, Sorcerer, Wizard,|"
              "Gambler, Actor, Juggler, Wanderer...|And so on, and so on.|"
              "Did you think it would tell you|something more... juicy?|How naughty!|",
    0x09D989: "{03D9}Read 'Personalities of Boys'?",
    0x09D99E: "{04D9} has six personality traits in all.|First, there are three that he starts with.|"
              "They are Honest, Funny and Kind.|Then there are three that awaken|under certain conditions.|"
              "They are Fiery, Dark and Curious.|The two with the highest numbers|"
              "decide the personality of {04D9}.|{04D9} and {04DA} each have 21 personalities.|",
    0x09DA64: "{03D9}Read on: 'How Traits Awaken'?",
    0x09DA81: "The three traits Fiery, Dark and Curious|can awaken in two ways.|"
              "First, by mastering a certain costume...|a trait may awaken.|"
              "When this happens, the gauge of that trait|suddenly jumps to 100.|Do not be alarmed.|"
              "For example, say the results after a battle|"
              "tell you that a Fiery side|has awakened in {04D9}...|"
              "The Fiery trait of {04D9} is now 100.|"
              "Second, by clearing a certain dungeon...|a trait may awaken.|"
              "When it awakens in this way,|the gauge does not move on its own.|",
    0x09DBE9: "{03D9}Read all there is on 'How Personalities Change'?",
    0x09DC09: "It's a globe.|You mustn't spin it for fun.",
    0x09DC25: "Croak, croak!|",
    0x09DC2C: "Right now you're '{04D8}', croak!|",
    0x09DC3D: "Right now you're 'Dad', croak!|", 0x09DC4F: "Right now you're 'Papa', croak!|",
    0x09DC5E: "Right now you're 'Big Bro', croak!|", 0x09DC71: "Right now you're 'Old Man', croak!|",
    0x09DC81: "Right now you're 'Mom', croak!|", 0x09DC93: "Right now you're 'Mama', croak!|",
    0x09DCA2: "Right now you're 'Big Sis', croak!|", 0x09DCB5: "Right now you're 'Boss', croak!|",
    0x09DCC5: "Right now you're 'Lord', croak!|", 0x09DCD9: "Right now you're 'My Dear', croak!|",
    0x09DCEF: "Right now you're 'Grand One', croak!|",
    0x09DD03: "Right now you're 'Great Leader'...|croak! That's a long one, croak...|",
    0x09DD2D: "Change what we call you, croak?",
    0x09DD3A: "{03D9}1: Change costumes{01}2: Change what we call you",
    0x09334F: "This little ball...|er, I mean, the {05C069}...|It lets you change how often you meet enemies.|"
              "It does the work of both|the {05C067}|and the {05C068}.|"
              "However often you use it,|it never runs out.|",
    0x09DD56: "Found inside: {05C073}.|",
    0x09DD66: "Use the items menu to put food into the Food Sack.|"
              "If your HP is low, you will recover it|simply by walking around, using up food as you go.|"
              "When the Food Sack is empty, you stop recovering.|Keep an eye on how much food is left.|",
    0x09DE01: "You already have 15 of these. You put it back.",
    0x09DE1C: "Found inside: {05C05A}.|",
    0x09DE2C: "A gel is a 'gummy', from a word for rubber.|But this is not rubber. It is a gummy candy.|"
              "And though it is a candy, it is not food but medicine.|How very mysterious!|"
              "In any case, this candy restores HP or TP.|And that, too, is very mysterious!|",
    0x09DEC3: "You already have 15 of these. You put it back.",
    0x09DEDE: "This does not seem to be a treasure chest.|Will you peek inside this very mysterious box?",
    **dict.fromkeys((0x07438C, 0x0800EC, 0x0840B7, 0x0863D7, 0x0886C3, 0x08E961, 0x09016E, 0x09D4E2),
                    "Take good care of plants. EVER GREEN"),
    **dict.fromkeys((0x0743A5, 0x08012F, 0x083018, 0x0840FA, 0x0863F0, 0x088706, 0x08E9A4, 0x0901B1, 0x09D53A),
                    "Are you sleepy?"),
}

from vwf_side_text import SIDE_ENTRIES  # noqa: E402
from rc8_early import ENTRIES as EARLY  # noqa: E402
from rc8_middle import ENTRIES as MIDDLE  # noqa: E402
from rc8_late import ENTRIES as LATE  # noqa: E402

MIXED_ENTRIES.update(SIDE_ENTRIES)
MIXED_ENTRIES.update(EARLY)
MIXED_ENTRIES.update(MIDDLE)
MIXED_ENTRIES.update(LATE)

# Map entries missed by the region and prose filters. Both gift messages
# keep their original 05 C8 A1 00 operands in the split-item path.
MIXED_ENTRIES.update({
    0x069C5A: "Zero",
    0x069F2C: "...???|Huh? Did you just say something?|",
    0x077427: "{03D9}Earth Cave:{01}Entrance",
    0x07765D: "Got an Arcana Card!|Arcana 0: The Fool|",
    0x077681: "What's up? Did you come to see me?|Hmm... The heart of earth? "
              "It's being thankful!|Here, I'll send you back outside!|",
    0x0776C5: "It's a rock. You're stuck between it and a hard place.",
    0x0776DC: "The door is shut.",
    0x0776EA: "What? Wanna fight!?|No way am I losing to someone who relies on a costume!|",
    0x077714: "You got the stolen oak box back!|",
    0x077730: "Running away!?|No way am I losing to someone who relies on a costume!|"
              "Come fight me as your real self!",
    0x077767: "There was a scroll inside.|A recipe for Oracle:|Artist + Magician.",
    0x081F4D: "Hey! Cless is back!|",
    0x083959: "Ukyu? Ukyu?|???????|",
    0x085214: "ROAR!!!", 0x085D1F: "ROAR!!!",
    0x0A3C2C: "{03D9}Devil's Tower:{01}Entrance",
    0x0A3C39: "{03D9}Devil's Tower:{01}Preparation room",
    0x0A3C48: "{03D9}Changing Room", 0x0A3C50: "{03D9}Rest Area",
    0x0A3C5A: "{03D9}Devil's Tower:{01}Final floor",
    0x0A3C6D: "{03D9}Open the save menu?", 0x0A3C7F: "{03D9}Leave the dungeon?",
    0x0A3C96: "Keh heh heh!|The name's Gremlin Lair!|A Spirit Trial, huh? What a pain...|"
              "Well, I guess I'll teach you about the evil in your heart!|"
              "Huh!? You'd rather skip it?|Too bad! Rules are rules! Here goes!|",
    0x0A3D23: "Ugh, what a pain... Here goes!|",
    0x0A3D3D: "Having a wicked side doesn't make you evil.|"
              "If you couldn't tell what was wrong...|how would you know what was right? See?|"
              "Good and evil are two sides of the same coin.|What matters is how you act.|"
              "Me, I'm rooting for evil! Keh heh heh!|",
    0x0A3DDE: "A Dark side has awakened in {04D9}!|",
    0x0A3DF2: "A Mean side has awakened in {04DA}!|",
    0x0A3E07: "Got an Arcana Card!|Arcana 16: The Tower|",
    0x0A3E2D: "Keh heh heh! Got time to kill, huh?|Or do you want to give in to your wicked side?|",
    0x0A3E5C: "Go on, get lost... Keh heh heh!",
    0x0A3E6C: "It's a statue of a demon called a gargoyle.",
    0x0A3E89: "The door is shut.",
    0x0A3E97: "Something appeared in the blank mirror!|You can see what's on the other side of the door!|",
    0x0A3EC6: "The door was an illusion!|",
    0x0A3ED5: "There was a scroll inside.|A recipe for Fisher:|Chef + Hunter.",
})

for ending, addresses in (
    ("bunny", (0x077799, 0x0777AE, 0x0777D0, 0x0777FD, 0x077809, 0x07781A, 0x077842, 0x077855)),
    ("usausa", (0x0A3F07, 0x0A3F1D, 0x0A3F40, 0x0A3F6D, 0x0A3F7A, 0x0A3F8C, 0x0A3FB4, 0x0A3FC8)),
):
    MIXED_ENTRIES.update(zip(addresses, (
        "{03D9}Eek! You found me, " + ending + "!|",
        f"Here, this is for you, {ending}!|",
        "(To all you good children out there:|please don't put funny words|at the end of everything you say.)|",
        f"Bye bye, {ending}!|",
        f"Ohh, that was scary, {ending}...|",
        "{04D9} and {04DA}...|were beaten... by Usapyon, of all things...|",
        f"Eek! Me run away, too, {ending}!",
        f"Eek! So scary, {ending}!|Run away, {ending}!",
    ), strict=True))
