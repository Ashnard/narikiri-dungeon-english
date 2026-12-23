"""Side quests and townspeople, written by hand in upper and lower case: the second half of MIXED_ENTRIES.

Same rules as vwf_mixed_text.py. A line whose Japanese occurs in several places is written once, at the first of them;
tools/dialogue_case.py gives it to the others.
"""

SIDE_ENTRIES = {
    # bank 19: the Tower of Druaga, the spirits' notes about requests
    0x064001: "{03D9}Tower of Druaga:{01}Entrance",
    0x064022: "{03D9}You'll lose all your floor items...|Leave the dungeon anyway?",
    0x064055: "{03D9}Hear the rules of this tower?",
    0x06406C: "Defeat every enemy shown on the map...|",
    0x06408D: "and a chest with a floor item will appear.|",
    0x0640AD: "Stand on top of this chest to take it.|You can go on to the next floor without it, but...|"
              "you may come to be very sorry later on...|",
    0x064103: "Now then, start!|",
    0x064125: ".|Take a look at it!|And remember... it is too late to be sorry afterwards.|",
    0x064144: "{03D9}A chest with a floor item appeared.|",
    0x064162: "My name is Druaga!|Come to me in the costumes of Gil and Kai!",
    0x064188: "The costumes of Gil and Kai began to shine.",
    0x0641B2: "There is some kind of barrier.|You cannot get any closer!|"
              "The right costumes for a fight with Druaga are...|",
    0x064207: "My name is Druaga!|Destruction! Destruction! Destruction!|Destructioooooon!|",
    0x064230: "My name is Druaga!|I shall rise again, no matter how many times!|Yes, no matter how many!",
    0x064256: "Thank you, Gil!|The demon Druaga has fallen.|I was defeated by Druaga,|and he turned me to stone.|"
              "Now, at long last, I can go home.|",
    0x0642AA: "(...They are really into it.)|",
    0x0642B9: "This world shall now be bathed in the light|of the Blue Crystal Rod.|"
              "May Anu, god of the sky, watch over you...|",
    0x064302: "(And they are... still really into it.)|",
    0x06431A: "Thank you, goddess Ishtar!|",
    0x06432C: "This golden armor|turns my courage into strength!|And with this sword, Excalibur, I struck the demon down!|"
              "I am the hero Gilgamesh!|",
    0x064372: "All wisdom! All power!|And... all courage!|Now I make my wish!|",
    0x06439E: "...is not here, for some reason!|Anyway, I make my wish!|",
    0x0643BD: "Now is the time! Let this world...|",
    0x0643D9: "be filled with the light|of the Blue Crystal Rod!|",
    0x0643EF: "(......|They really are, all the way...)|(...into it.)|",
    0x064426: "Stand on top of this chest to take it.|",
    0x064441: "The statue of a warrior.|It won't start to move.",
    0x0644A1: " is now yours.|Hear about floor items?",
    0x064531: ".|Floor items, by the way...|vanish when you leave the Tower of Druaga!|"
              "Then you'll have to get them all over again...|"
              "Also, somewhere, someone will tell you|how many items you have found.|These floor items are not counted there.|"
              "They are a very special kind of item.|",
    0x0645C9: "{03D9}A chest with a floor item appeared.",
    0x0645E6: "You got {05E803}.|",
    0x064734: "In this world, there are things|that are better left unknown.|",
    0x06477B: "A fire is burning,|but strangely, it isn't hot.|Its flames flicker as if they were telling you something.",
    0x0647C3: "O sinful one...|Come to know the hearts of people...|Grant six of their wishes.|",
    0x064860: "The wishes of the people number thirty in all.|...Oh!|You have granted every last one of them!|",
    0x064898: "The wishes of the people number thirty in all.|...Oh!|You have found No.28, 'Encounter!'",
    0x0648CE: "The wishes of the people number thirty in all.|...Oh!|You have granted all of them but No.28!|"
              "The last wish is near...",
    0x064917: "The wishes of the people number thirty in all.|Of these, No.28...|appears only under very hard conditions...|"
              "Will you be able to find it, I wonder...",
    0x064964: "The wishes of the people number thirty in all.|Of these, No.20, No.28 and No.30...|"
              "cannot be granted by you as you are now.|Go and look for the other 27 requests.",
    0x0649CD: "Do you know of Clovis, the swordsman|they call the Dragon Buster?|"
              "He hunts the dragon that took Princess Celia captive.|"
              "Clovis the Dragon Buster...|He is the true swordsman of fire.",
    0x065150: "A pillar of ice.|It looks hard. Rock hard.",
    0x065178: "O sinful one...|Come to know the hearts of people...|Grant eight of their wishes.|",
    0x065215: "Of all the items there are,|you have found {06E803} kinds.|",
    0x065230: "The kinds you have never seen|number {06E806}.|",
    0x06524A: "You have found every item there is.|",
    0x06525E: "{05C032} is made from {05C01D} and a '?'.|Do you know what costume this '?' is?|"
              "It is a swordsman of fire...|But it is not {05C01E}...",
    0x0652A9: "Do you know how to make the costume|of the Time Warrior Cless?|"
              "Do not always hurry ahead.|To go back is also a path you can take.",
    0x065C02: "Once you're dead, that's the end of it.|Who cares what happens after that...|You think so too, don't you?|",
    0x065DDB: "A tiny building.|It looks just like a toy.",
    0x065DF7: "A tiny town.|It makes you feel as if you had grown very, very big.",
    0x065ECC: "Accessories have ranks, from F up to A,|according to what they can do.|"
              "Those of rank A are held by the enemies|in the Tower of Druaga...",
    0x065F16: "Accessories have ranks, from F up to A,|according to what they can do.|"
              "Those of rank A|cannot be found by you as you are now.",
    0x066407: "A boat that is sure to sink|if two people stay on board...|Say that you are on it, with someone else.|"
              "What will you do?|Will you push the other one off?|Or will you jump off yourself?|Or else...|......|",
    0x066674: "Is this... a gravestone?",
    0x066736: "Up to now, the two of you...|have run into enemies {06E803} times.|"
              "Whether that is many or few|is for you to decide.",
    0x067160: "It is giving off a mysterious light.",
    # bank 1B: the Thunder Cave
    0x06CA97: "{03D9}Turn the switch off?", 0x06CAA8: "{03D9}Turn the switch on?",
    0x06CAB8: "Suddenly, electricity ran through the floor!|"
              "...And thanks to that,|your blood is flowing better than ever.|Fully healed!|How very mysterious!",
    0x06CCBD: "A strange machine.|Click, clack, whirr, clunk...",
    # the rabbits in the dungeons
    0x06CD39: "{03D9}Eek! You found me, biririn!|", 0x06D85D: "{03D9}Eek! You found me, pyon!|",
    0x06F173: "{03D9}Eek! You found me, mao!|", 0x06FE8F: "{03D9}Eek! You found me, usausa!|",
    0x0723AB: "{03D9}Eek! You found me, hanyara!|", 0x073C70: "{03D9}Eek! You found me, bunny!|",
    0x06CD51: "Here, this is for you, biririn!|", 0x06D872: "Here, this is for you, pyon!|",
    0x06F188: "Here, this is for you, mao!|", 0x0723C2: "Here, this is for you, hanyara!|",
    0x073C85: "Here, this is for you, bunny!|",
    0x06CD66: " is now yours.|",
    0x06CD76: "(To all you good children out there:|please don't put funny words|at the end of everything you say.)|",
    0x06CDA3: "Bye bye, biririn!|", 0x06D8C1: "Bye bye, pyon!|", 0x06F1D7: "Bye bye, mao!|",
    0x072413: "Bye bye, hanyara!|", 0x073CD4: "Bye bye, bunny!|",
    0x06CDB2: "Ohh, that was scary, biririn...|", 0x06D8CD: "Ohh, that was scary, pyon...|",
    0x06F1E3: "Ohh, that was scary, mao.|", 0x06FF00: "Ohh, that was scary, usausa...|",
    0x072421: "Ohh, that was scary, hanyara.|", 0x073CE0: "Ohh, that was scary, bunny...|",
    0x06CDC6: "{04D9} and {04DA}...|were beaten... by Usapyon, of all things...|",
    0x06CDEE: "Eek! Me run away, too, biririn!", 0x06D906: "Eek! Me run away, too, pyon!",
    0x06F219: "Eek! Me run away, too, mao!", 0x06FF3A: "Eek! Me run away, too, usausa!",
    0x072459: "Eek! Me run away, too, hanyara!", 0x073D19: "Eek! Me run away, too, bunny!",
    0x06CE04: "Eek! So scary, biririn!|Run away, biririn!", 0x06D919: "Eek! So scary, pyon!|Run away, pyon!",
    0x06F22C: "Eek! So scary, mao!|Run away, mao!", 0x06FF4E: "Eek! So scary, usausa!|Run away, usausa!",
    0x07246E: "Eek! So scary, hanyara!|Run away, hanyara!", 0x073D2C: "Eek! So scary, bunny!|Run away, bunny!",
    # the thief and the merchant
    0x06D47A: "Hey, hey...|Ain't this a bit too little?|",
    0x06D490: "Ho ho ho ho...|I know nothing about that, zamasu.|Thieves are always quick to betray you, zamasu.|"
              "Even if you pay them well, they betray you, zamasu!|I have no money to throw away, zamasu.|",
    0x06D4E6: "Oh? What's this? A silly child,|and not even a cute one, zamasu.|Ho ho ho ho...|"
              "Very soon, that shop will be mine, zamasu.|Ho ho ho ho... (cough) (cough)!|",
    0x06D52F: "You cheapskate!|One of these days, you're gonna pay for this!|",
    0x06D547: "You two know that {04C007}?|",
    0x06D55A: "{04DA} thought for a moment...|and then told the man about the item shop.|",
    0x06D596: "......|That {04C007}...|All right. It'll be just like he said...|I'm gonna betray him, all right...|",
    0x06D5C4: "The one who switched that loan paper...|was me.|",
    0x06D5E3: "I'm the one who sneaked into the item shop.|I switched the papers, just like I promised.|"
              "But nobody told me|what to do with the one I took.|"
              "Here, you can have it.|All you gotta do is switch them back again.|"
              "Mind you, that ain't gonna be easy.|...The rest is up to you.|",
    0x06D67D: "You got the real loan paper.|",
    0x06E6A3: "Oh my... dear me...|A child who isn't cute, and silly,|and always butting in...|"
              "And very good at bluffing, too, zamasu.|Pretending to be a great merchant...|"
              "What a naughty child you are, zamasu!|You won't fool me again, zamasu!|",
    0x06E709: "1: Punch {04C007}{01}2: Hold back for now",
    0x06E720: "{04D9} was about to throw a punch...|But {04DA} stopped him.|",
    0x06E742: "{04D9} just managed to hold back.|",
    0x06E753: "Ho ho ho ho ho...|", 0x06E75D: "(Cough) (cough) (cough)!|",
    0x06E76B: "Ho ho ho ho ho...|It is nothing, zamasu.|You see... I've decided|to stop fighting with you two, zamasu.|"
              "I've thought about everything I did,|and I'm sorry for it, zamasu...|"
              "Nothing good ever comes|of having you as enemies, zamasu.|So this time...|"
              "I've decided to have you on my side, zamasu.|You children take on all kinds of requests, zamasu.|"
              "So your next request will come from me, zamasu.|",
    0x06E840: "Will you take on the request?",
    0x06E850: "Ho ho ho ho ho...|Whatever you may say...|I had already made up my mind to ask you, zamasu.|"
              "This time, I'm going to get rich with a casino, zamasu.|So I'm looking for a gambler, zamasu.|"
              "And that will be you, zamasu!|You'll get a nice, big share, zamasu!|",
    0x06E8DC: "1: Punch him this time{01}2: Hold back even more",
    0x06E916: "{04D9} clenched his teeth and held back.|",
    0x06E929: "{04DA} thought about {04C007}.|",
    0x06E940: "It made {04DA} feel very sad.|",
    0x06E955: "Did you bring me my bag, zamasu?|It's full of papers and tools, zamasu.|"
              "And every one of them|is for tricking people, zamasu.|They're going to make me rich, zamasu!|"
              "First, I'll grab a building for the casino, zamasu!|Then you'll be the star of the show,|"
              "as my cheating gambler!|Ho ho ho ho...|What a perfect plan, zamasu!|",
    0x06EA0A: "1: That does it! Punch him!{01}2: Hold back to the very end",
    0x06EA47: "{04D9} clenched his fists with all his might,|and still held back.|",
    0x06EA5B: "{04DA} had been silent until now.|Suddenly, she ran forward!|",
    0x06EA75: "Wh... what is it, zamasu?|No violence, please, zamasu!?|",
    0x06EA94: "...Why...?|...Why...?|You're... You're such a lonely man...|"
              "There must be... some things...|that money can't get you...|",
    0x06EAE5: "{04DA} stood in front of {04C007}...|and cried... She just cried and cried...|",
    0x06EB0E: "...Hmph!|Those tears of yours...|won't fool me, zamasu...|What good... does crying do, zamasu...?|",
    0x06EB4D: "......|(Cough) (cough) (cough)!|(Cough) (cough) (cough)!|(Cough) (cough) (cough)!|",
    0x06EB7F: "Money...|I have nothing... but my money, zamasu!!!|",
    0x06EBB3: "People's hearts...|Trust... friendship...|All those many things that money can't buy...|",
    0x06EBE8: "I know about all that!!!|Of course I know!|But now... It's too late now!|What am I supposed to do!!!|"
              "I... My whole life...!|What was it all for!?|Answer me!|Go on, answer me!!!|",
    0x06EC53: "To a child...|I must look like a filthy grownup...|A dirty... sly old grownup!|...But you know...|"
              "it goes the other way, too...|To a grownup, the innocence of a child|can be hard to bear!|"
              "...Do you think that everyone|is pure and innocent?|"
              "Do you think that an innocent heart|is enough to move people?|To touch them?|"
              "...There's no way that it is!|...Do you think you can change anyone|with tears like that!?|",
    0x06ED4A: "I've had enough of this sob story...|I'm... (cough)... I'm leaving!|",
    0x06ED7A: "...Little girl...|Let me tell you one more thing...|I'm... going to die soon...|"
              "Maybe it's my punishment,|for doing bad things for so long...|"
              "This body of mine... won't last much longer...|It can't be cured...|I can't be saved...|"
              "...Little girl...|Let me tell you one more thing|that money can't buy...|"
              "It's... (cough) (cough)!|It's your own... life.|Money can't buy you your life...|"
              "But... all my life,|I did nothing but save up money.|So... until the very end...|"
              "that's what... I'm going to do...|......|Listen to me, talking such nonsense...|...zamasu...|"
              "We'll never... meet again...|...zamasu...|",
    0x06EEF0: "{04C007} threw something to {04DA}.|",
    0x06EF0A: "You received {05C071}.|",
    0x06EF94: "Request No.26: Closed...|",
    0x06EFAC: "(Reward for success)|0 Gald.|",
    0x06EFC1: "A statue of the demon called Gargoyle.",
    0x06EFEC: "This time, I'm going to get rich with a casino, zamasu.|So I'm looking for a gambler, zamasu.|"
              "And that will be you, zamasu!|You'll get a nice, big share, zamasu!|",
    0x06F048: "Hm? You're dressed as a gambler already, zamasu?|How very eager, zamasu.|Then here is my next request, zamasu.|",
    0x06F086: "Hm? You do have the gambler costume, zamasu?|Then here is my next request, zamasu.|",
    0x06F0B1: "Hurry up and find me|a gambler costume, zamasu.|",
    0x06F0CC: "I forgot something in the ninja village, zamasu.|"
              "It's at the food shop,|with that batty old woman, zamasu.|My precious bag.|Go and get it for me, zamasu.|",
    0x06F154: " is now yours.|",
    0x06F164: ": you can't carry any more of these.",
    0x06FAB6: "Here is Ulysses, who ran away from Valhalla Town.|It seems... that he cannot move.|",
    0x06FE4C: "You don't have {05C06B}.|",
    # bank 1C: Maxwell once more, the ancient weapon, Francine
    0x070EBC: "Ho, ho, ho. You've climbed a long way up...|My name is Maxwell...|"
              "Have you two ever thought about|how this world came to be?|It is all made of four elements:|"
              "earth, water, fire and wind.|It seems that you have shown your strength to all four.|"
              "Well then... Shall we begin?|",
    0x071320: "The Mystery Pot began to shine.|",
    0x072245: "It seems that this...|is the delta 'closest to the direction of death'.|(That is, the one farthest north.)|"
              "It bears the same sign as the stone tablet.|",
    0x072288: "The ancient weapon lies silent.",
    0x07229D: "You read the sign.|'O thou who hast woken me,|behold my great power!'|",
    0x0722CA: "You destroyed the ancient weapon.|Sadly, the ancient relic that Silver was looking for|"
              "was not a treasure at all.",
    0x07230E: "You ran away.",
    0x072317: "But... you couldn't understand|what the sign means.|You need the skill Decode.|",
    0x072349: "Is this the delta?|Nothing in particular happens.|",
    0x072367: "What... in the world is this?",
    0x073654: "A happy tune began to play.", 0x073666: "A brave tune began to play.",
    0x073679: "A frightening tune began to play.", 0x07368C: "A sad tune began to play.",
    0x0738CD: "It is giving off a mystical light.|...How beautiful.",
    0x0738EE: "The statue of a goddess.|She has a gentle face.",
    0x073919: "O child with a kind heart...|You may enter...|Have you granted the wishes|of three people or more?|",
    0x073971: "Requests solved: {06E806}.|The door did not open.",
    0x073999: "There's a girl in a place like this.|Talk to her?",
    0x0739B6: "1: Where did you come from?{01}2: What are you doing here?",
    0x0739D5: "I... I came from Valhalla Village.|",
    0x0739EB: "I came to see the Spirit of the Moon...|",
    0x073A02: "1: Why the Spirit of the Moon?{01}2: How will you get home?",
    0x073A21: "I want to ask her|to make Papa and Mama better again.|",
    0x073A3E: "There's a way out right here,|so I can go home by myself.|",
    0x073A58: "It seems that is not her name.",
    0x073A68: "...How did you know?|Yes, I'm Francine.|",
    0x073A85: "{04D9} told her what they had heard in Valhalla Village.|"
              "He told her that her mother|was desperately looking for her, too...|",
    0x073AC0: "I knew it. Papa...|doesn't remember me.|......|Mama...|I'm sure... I told her where I was going.|......|......|"
              "Papa's job was digging for stones...|But... one day, the tunnel fell in on him...|"
              "He hit his head,|and there wasn't enough air...|After that, Papa forgot all kinds of things...|"
              "He even... forgot about me.|......|......|Mama isn't herself anymore, either.|She can never calm down.|"
              "I'm worried about Papa and Mama,|so I'll... go home now.|",
    0x073BE4: "The Lion wishes...|for a brave song.", 0x073BFA: "The Water Bearer wishes...|for a sad song.",
    0x073C11: "The Maiden wishes...|for a happy song.", 0x073C27: "The Scorpion wishes...|for a frightening song.",
    # bank 1D: Valhalla Village
    0x074001: "{03D9}Valhalla Village.|",
    0x07400B: "You feel as if the dowsing pendulum moved...|",
    0x074022: "{04DA} seems to have sensed something.|Press A to search more closely.|",
    0x074051: "Did you see... something just now?|Could it have to do|with where Francine has gone?|",
    0x074083: "{03D9}Memory's House", 0x07408D: "{03D9}Empty House", 0x074093: "{03D9}The Hearty Man's House",
    0x0740A1: "{03D9}Haru's House", 0x0740A9: "{03D9}The Noisy House", 0x0740B4: "{03D9}Francine's House",
    0x0740C0: "{03D9}Item Shop{01}'Eagle'", 0x0740CE: "{03D9}Costume Shop{01}'Albatross'",
    0x0740E4: "Listen to me, {04C007}.|We're rich now.|There's just one thing you can trust in this world,|"
              "and that's money!|Money is power!|So don't you ever waste it!|"
              "All those people who looked down on us until now...|"
              "With the power of money, we'll show them!|",
    0x07416E: "Say, for example...|you tell someone to act like a dog.|Normally, nobody would ever do that...|"
              "But what if you put down 1000 Gald?|",
    0x0741B8: "I... still wouldn't do it...|",
    0x0741C6: "Is that so... Then what about 10000 Gald?|Or how about 100000 Gald???|Or 1000000 Gald!!!|",
    0x07420E: "Now you're not so sure...|Am I right? {04C007}!|Heh heh heh...|Yes, there's no doubt about it...|"
              "Money! As long as you have money...|you can even control people's hearts!|"
              "That's what I found out|when I became rich!|",
    0x07427A: "Papa... Papa...|I...|",
    0x07428D: "Listen! {04C007}!|You have to save up more money!|More and more!|You have to get rich!!!|"
              "Yes... If you do that...|then anybody at all...|will do what you want...|We'll show them all!|"
              "Remember this well! {04C007}!|The one with a lot of money|is the better man!|",
    0x074333: "It's a tree.|A tree, a tree, a treetreetree.",
    0x07433F: "Welcome...|", 0x07434A: "Welcome.", 0x074354: "Will you buy something...?|",
    0x074366: "We have just the right costume for you!|",
    0x074384: "It's a desk.", 0x0743AD: "It's a bag.|All sorts of things are inside.",
    0x0743BF: "It's a box for small things.",
    0x0743C9: "You mustn't open other people's drawers|without asking.",
    0x0743E8: "The box is here. Here is the box.",
    0x0743F7: "It swung hard, and then it stopped!|You dig into the ground!|",
    0x074419: "You dug up the red piece|of the stone tablet.|", 0x074431: "You dug up the black piece|of the stone tablet.|",
    0x074449: "You dug up the white piece|of the stone tablet.|",
    0x074461: "You have found all three pieces|of the stone tablet.|",
    0x074479: "The pieces joined into a single tablet.|To look at the Treasure Tablet...|"
              "open Items, choose Use, then Key items,|and then the Treasure Tablet.|",
    0x0744C6: "Hmmmmm...|It's swinging hard.|", 0x0744DD: "Hmmmm...|It's swinging round and round.|",
    0x0744F4: "Hmmm...|It moved a little.|", 0x074508: "Hmm...|You feel as if it twitched.|",
    0x074520: "Hm...|It's hardly moving at all.|",
    0x074534: "You feel as if the pendulum is moving...|But {04DA}, as she is now...|"
              "cannot feel what the movement means.",
    0x0747FA: "When Lucy saw the costume {04DA} was wearing...|she began to talk, as if afraid of something.|",
    0x07482B: "A princess...|I'm... a princess...?|No... I'm not. I'm...|I'm...|I'm...|",
    0x074867: "...Oh!|Dad!|Mom!|",
    0x07487B: "They're both... They're both... gone...|",
    0x0748A3: "What have I... been doing... all this time...?|What should I... do now...?|"
              "But I'm... alive.|When I lost Dad and Mom...|I died, once...|"
              "If I think of it like that...|I feel that I can bear anything...|"
              "I'll... do my best...|Will you... take this from me?|",
    0x074951: "You received {05C031}.|",
    0x07495F: "Request No.14 solved!",
    0x074972: "Reward: 1850 Gald.|",
    0x07498A: "Lucy looked at {04DA} for a moment...|But her eyes were still wandering,|somewhere far away.",
    0x0749C0: "Lucy only said 'Princess...',|over and over again...|"
              "Her eyes were wandering,|somewhere far away.",
    0x0749FA: "I'm... alive now.|When I lost Dad and Mom...|I died, once...|If I think of it like that...|"
              "I feel that I can bear anything...",
    0x074A4F: "My dad and my mom|both died in the war...|But I'm all right...|You know, I'm really...|"
              "the princess of a far country...|But there was some trouble,|so I was left here in this village...|"
              "So... one day, I'm sure of it,|someone will come for me...|Hee hee... And then...|"
              "When they come for me,|I'll go back to my castle...|Because I'm...|...a princess!|"
              "Princess Lucy...|can fly in the sky...|Hee hee hee hee...|Aha ha ha ha ha ha......|",
    0x074B40: "Such a little girl...|The poor thing...|Isn't there anything we can do for her...?|",
    0x074B81: "That child's heart|is about to break for good...|She lost her father and her mother|"
              "to the war, all at once...|Now she's shut herself up|in a world of her own dreams.|"
              "I wish we could do something for her...|",
    0x074BEA: "That child's heart|is about to break for good...|She lost her father and her mother|"
              "to the war, all at once...|Now she's shut herself up|in a world of her own dreams.|"
              "I wish we could do something for her...",
    0x074F0C: "{03D9}1: Not coming back  2: Dad, too{01}3: Cheer up  4: Grow up",
    0x0750C6: "You received {05C070}.|You received {05C047}.|",
    0x0750E1: "Request No.5 solved!", 0x0750F3: "Reward: 500 Gald.|",
    0x0754B0: "Request No.6 solved!", 0x0754C2: "Reward: 300 Gald.|",
    0x075AD1: "This is Valhalla Village.|You can dig up precious stones|in the mountains near here...|"
              "So more and more people are coming here.|This village is going to be big!",
    0x075B1A: "We're miners.|Our job is to go into the mountains|and dig up stones!|"
              "And I don't mean just any stones.|...I mean T R E A S U R E!",
    0x075B8F: "Dig, dig, dig, and carry it all away!|...And don't you let the others have any of it!|"
              "We're filthy rich!|Woohoohoohoohoo!",
    0x075BD0: "Long ago, our forefathers were poor...|Some days, they didn't even have|anything to eat...|"
              "But here... here in this village!|We found a great treasure!|We've become rich!|......|......|"
              "Ha ha ha ha...|...We did it!",
    0x075C53: "Little Francine...|Where has she gone, I wonder?|I want to play with her again...|",
    0x075C87: "Dad never plays with me at all lately.|All he thinks about is digging up stones.|...I'm bored.",
    0x075CC3: "It's a sad thing|when people's hearts grow hard from being poor...|"
              "But it's even uglier|when they're blinded by greed...|There's nothing I can do about it...|"
              "(Sigh)...|I just can't bear to see it.",
    0x0746FB: "My wife...|She could never believe our son was dead.|She waited for him for twelve years...|"
              "One day in the thirteenth year,|she turned to the front door and called|his name over and over...|"
              "'He's come home!' she cried.|There was a strange look in her eyes.|"
              "Her heart had gone to join our son...|......|My wife? Who's that?|"
              "My son? Did I ever have a son?|Oh... my head hurts...",
    0x075D2E: "Ahh, the precious stones...|They're mine!|They're all mine...",
    0x075DAB: "{03D9}1: I just came to say hello.|2: Please tell me your name.",
    0x075DCE: "Hey there! Live your life with a bang!|",
    0x075E14: "Paint a portrait of Robert?",
    0x075E2B: "Man, I could do with a drink!|Gah ha ha ha!|",
    0x075E6C: "{03D9}1: I just came to say hello.|2: Please let me paint you.",
    0x075EBE: "...What, is there something you want?|",
    0x075F9D: "The portrait is finished.",
    0x076017: "{03D9}Stubborn as a mule, a true craftsman!|Costumes made to order!|",
    0x076036: "Hey! You two!|Please, listen to me!|My precious, precious...|My Francine...|"
              "She's gone off somewhere...|I don't know where!|Please!|You have to look for her!|",
    0x0760A6: "Without my Francine...|What... what am I going to do...?|But I have no idea... where she went!|",
    0x0760EC: "{04D9} asked the woman about Francine.|",
    0x076108: "Without my Francine...|What... what am I going to do...?|But I have no idea... where she went!",
    0x07614D: "{04D9} asked the woman a question.|'Is Francine the dog that you keep?'|",
    0x076179: "A dog? My Francine?|What a thing to say!|My Francine is my precious daughter!|"
              "Really! What are you talking about!",
    0x0761C0: "{04D9} asked the woman a question.|'Your husband says she's a dog...|What kind of dog is she?'|",
    0x0761F2: "That man!|He must be out of his mind!|Why, oh, why...|would Francine be a dog?|"
              "I gave her the best food that I could...|I gave her the best clothes that I could...|"
              "I love my Francine so much...|Why... Why would he call her a dog?|"
              "Oh, my Francine!|My precious daughter...|Where have you gone!",
    0x0762AA: "{04D9} said this to the woman.|'We can't look for her|if we don't know what kind of dog she is...'|",
    0x0762DE: "That man...|has forgotten everything...|Our little Francine...|Our own...|"
              "our own precious daughter,|and he's forgotten all about her!|"
              "He isn't fit... to be called a father anymore!",
    0x07633E: "You asked if there were any clues|to where Francine might be.|",
    0x07635E: "You'll look for my Francine!|...Thank you...|But I don't know... where she's gone.|"
              "...Come to think of it...|There was a child|who often used to play with her...|"
              "Oh, my Francine!|My precious daughter...|Where have you gone!|",
    0x0763F3: "Oh! My little Francine...!|I'm so glad you're back!|Without you...|what would I ever do...?|"
              "Don't you go away again!|Not ever again...|......|...Yes, I know.|"
              "I'll give a proper thank you|to the ones who looked for you.|",
    0x076483: " is now yours.|You received {05C00E}.|",
    0x07649B: "Request No.21 solved!", 0x0764AE: "Reward: 3000 Gald.|",
    0x0764C6: "Oh! My little Francine...!|I'm so glad you're back!|Without you...|what would I ever do...?|"
              "Don't you go away again!|Not ever again...",
    0x07651D: "Honestly, my wife makes such a fuss...|A pet wanders off somewhere,|and she cries about it, day after day!",
    0x076558: "{04DA} asked the husband about Francine.|",
    0x076575: "...My wife makes such a fuss...|Francine is just the dog we keep.",
    0x0765A9: "{04DA} asked the husband a question.|'Is Francine your daughter?'|",
    0x0765D4: "Good grief...|It's fine to love your pet, but...|to go and call her a daughter...|"
              "That's what they call|spoiling someone like a cat.|Or in Francine's case, like a dog?|"
              "Honestly... I can't be bothered with this!",
    0x07664B: "{04DA} said this to the husband.|'Your wife says that she's your daughter.'|",
    0x076679: "...You two...|You should stop humoring that woman!|You're being kind to her,|"
              "so she just gets worse.|You must be busy, too.|"
              "I'd feel bad about making you go|and look for a dog.|Please forget all about Francine.",
    0x0766FE: "{04DA} said this to the husband.|'Your wife is sad,|because you've forgotten your own daughter.'|",
    0x076735: "Since when am I|the father of a dog!|Even between husband and wife...|"
              "there are things you just don't say!|...Right now, I'm very upset!|......|......|"
              "...You two...|I'm asking you, too.|Please find Francine for us.|"
              "If you don't,|that woman will never be herself again.",
    0x076807: "Hm, I don't know...|Why don't you ask the other people|in the village?",
    0x07682B: "......|Who in the world are you?|No... It's not just that...|I...|Who in the world am I?",
    0x07686C: "One day, Papa and Mama|will be like they used to be...|And they'll love each other again, just like before.|"
              "That's what I believe.",
    0x0768CA: "You got {05C01C}.|", 0x0768D9: "You can't carry any more {05C01C}.",
    0x0768EB: "{03D9}1: Made to order  2: Explain{01}3: Costumes you've made",
    0x07691F: " Gald.|",
    0x076927: "You need at least two costumes|that you've mastered.",
    0x076A4D: "(How to make the special costumes|you have heard hints about)|",
    **{at: "How to make {05C0%s}:|%s.|" % (made, parts) for at, made, parts in (
        (0x076A6D, "32", "{05C01D} + ?"), (0x076A85, "4E", "? + {05C049}"), (0x076A9D, "4F", "? + {05C028}"),
        (0x076AB5, "33", "? + {05C00F}"), (0x076ACD, "34", "? + {05C042}"), (0x076AE5, "50", "? + {05C027}"))},
    0x077437: "{03D9}Room of back and forth",
    0x0774A6: "This stone statue can be moved|by pushing or pulling it.|",
    0x0774C4: "Hear it once more?",
    0x0774D1: "(How to push and pull)|",
    0x0774E3: "Stand next to the statue...|and hold down the A button.|Then move with the control pad.|",
    # bank 1E: the ninja village
    0x078001: "This is the hidden village of the ninja.|One of the Time Warriors,|the kunoichi Suzu, lives here.",
    0x07802B: "{03D9}Ninja Village",
    0x078034: "Ah, there you are!|Lady Suzu is waiting for you.|",
    0x07804D: "{03D9}Theater Practice Room", 0x078059: "{03D9}Inside the Well", 0x078061: "{03D9}Spirit Training Hall",
    0x078070: "{03D9}Food Shop{01}'Kurikinton'", 0x078081: "{03D9}Ukiyoe Artists' Training Hall",
    0x078094: "Ho ho ho...|So now is my big chance...|(Cough) (cough)!|...za... masu...|",
    0x0780C2: "Eh? My father...?|...My old father has long since|gone to the next world...|",
    0x0780EC: "No, zamasu! My chance!|My chance to get rich... zamasu!|",
    0x07810B: "Eh? My father's getting rich?|Goodness me...|How does he get rich in the next world?|",
    0x078135: "Mwaaaah!!!|...zamasu!!!|(Cough) (cough) (cough)!|",
    0x078155: "Oh, a child who isn't cute, and silly,|and always butting in, zamasu.|",
    0x078178: "Was that just now...|the past... of {04C007}?|Money is power...|Money is everything...|"
              "The one with a lot of money|is the better man...|"
              "{04C007} grew up|being taught such things...|{04DA} suddenly felt very sad...|",
    0x07820E: "Anger...|Know that it takes away your cool judgment.", 0x078233: "Joy...|Know that it makes others envy you.",
    0x078252: "Pity...|Know that it can cost you your life.",
    0x078274: "Laughter...|Know that it shows where your heart is open.",
    0x078293: "People are full of sin,|just by being alive.|But... a ninja...|"
              "must live and bear|an even greater sin...|Suzu...|My poor child...|"
              "You were born|with the god of death at your side...|"
              "And you are fated to live your life|with the god of death beside you...|",
    0x078328: "You got a hint for the made to order Suzu costume!",
    0x078343: "A bamboo grove.|It would bamboozle anyone.", 0x078355: "It's what you call a rock.|It rocks.",
    0x078378: "The water is boiling.|Bubble, bubble!", 0x07838A: "Straw bales. That's the last straw.",
    0x078394: "It's a bag.|It's in the bag.",
    0x0783AE: "A shelf ashelf ashelf ashelf.|(Now say that three times.)",
    0x0783CF: "It be a low table...",
    0x0783DD: "...This is the village of the ninja.|It's supposed to be a hidden village, but...|"
              "right now, a strange merchant|has found his way in here.|He should be at the food shop, 'Kurikinton'...",
    0x07842F: "This is the village of the ninja.|Ninja live in hiding,|where no one can see them.|"
              "Um, since it's a hidden village,|I want you two to keep it a secret.|...I said, it's a secret.",
    0x078486: "I'm picking tea leaves.|If you ask me, green tea is the best.|"
              "Tea goes with rice.|Everyone knows that.",
    0x0784BD: "...Little Suzu is a fine girl.|She's only a child,|but she has the power to draw people to her.|"
              "Those who stand above others|have a kind of light about them.|I suppose you could call it dignity.|"
              "Little Suzu has that light.|...Mind you, she's a bit scatterbrained at times.|...That just makes her all the dearer.",
    0x078565: "This is the headman's house.|There are lots of traps set|inside the house...|"
              "so if you aren't careful...|it'll cost you your life...!|"
              "...That's how careful you should always be.|The traps have been removed for now.|You can go in without worry.",
    0x0785EC: "The things I eat, I make myself.|The things I use, I make myself.|"
              "That's what you call self sufficient.|You shouldn't always rely on others.",
    0x07863D: "Cooking rice is part of my training, too.|A woman's training is very hard, you know.",
    0x078666: "The well in the ninja village...|leads to the Cave of Trials.|Please be careful not to fall in.",
    0x0786A5: "{03D9}1: About {04C007}'s bag{01}2: I came to shop",
    0x0786BF: "Oh yes, that man who kept saying 'zamasu'|left something here.|"
              "...A bag? Oh... The one who swallowed|a cat of that name?|...No?|Oh, you mean a satchel.|"
              "Why didn't you say so...?|...Is it this one?|",
    0x078729: "You received {04C007}'s bag.|",
    0x07873D: "Oh, welcome.|",
    0x078749: "I am an ukiyoe artist.|But... lately, I cannot paint|a picture that feels right.|"
              "I don't want to simply paint,|but something more...|"
              "I want to paint pictures|that make people happy when they see them...|",
    0x0787A2: "Hm...! You there...|Your name is {04D9}?|You have a talent|for drawing funny pictures, don't you?|"
              "Would you draw one|and let me see it?|",
    0x0787F9: "I'm looking forward to something so funny|that one look will make me laugh.|",
    0x07881C: "They say there is an artist somewhere,|quite unlike the usual kind...|A very funny one...|"
              "I would like to meet that person...|",
    0x078857: "{04D9} drew a manga and showed it.|(In reality, this is work|that takes a very long time.)|",
    0x078888: "...Ha ha ha!|This is so funny!|...I see! The secret of drawing funny pictures!|I have learned it from you!",
    0x0788BA: "You received {05C070}.|",
    0x0788C8: "I see... It is very well drawn.|But... there must be a picture|that makes you laugh with one look...|"
              "Next time, would you try|to draw something like that?|I'm sorry to ask it of you.|"
              "(To draw a different picture...)|(why not try changing|the personality of {04D9}?)",
    0x07895A: "{03C004}........|{03DA}The drawing itself is good, but...|perhaps it is too much of a work of art...|"
              "And no idea for the story|comes to mind at all.|",
    0x0789BD: "{03C004}........|{03DA}The drawing has a style all its own...|with a most unusual sense of taste.|"
              "The composition is bizarre,|and the lines are all crooked.|...In short, it's bad.|"
              "Nobody will understand the story, either.|",
    0x078A40: "I have already learned the secret.|Now there is the other artist over there...|"
              "She is searching for a picture|that gives people dreams.",
    0x078A88: "{04D9}...|No, please let me call you Master!",
    0x078AA3: "I am an ukiyoe artist.|But... lately, I cannot paint|a picture that feels right.|"
              "I don't want to simply paint,|but something more...|"
              "I want to paint pictures|that give dreams to those who see them...|",
    0x078B00: "Oh...! You there...|",
    0x078B0F: "Your name is {04DA}?|You have a talent|for drawing pictures full of dreams, don't you?|"
              "Would you draw one|and let me see it?|",
    0x078B5D: "Please show me|a wonderful work...|one that gives dreams to all who see it.|",
    0x078B8D: "They say there is an artist somewhere,|quite unlike the usual kind...|"
              "One who draws pictures|that come with a story...|I would like to meet that person...|",
    0x078BCF: "{04DA} drew a manga and showed it.|(In reality, this is work|that takes a very long time.)|",
    0x078C00: "......|It's wonderful...|{04DA}... I can feel your dreams.|"
              "The secret of drawing pictures|that give people dreams...|I have learned it from you!",
    0x078C42: "You received {05C06F}.|",
    0x078C50: "I see...|So this is a picture with a story...|It is quite enjoyable.|"
              "But what I am looking for|is something that gives people dreams.|"
              "Next time, would you try|to draw something like that?|I'm sorry to ask it of you.|"
              "(To draw a different picture...)|(why not try changing|the personality of {04DA}?)",
    0x078DDD: "I have already learned the secret.|Now there is the other artist over there...|"
              "It seems that he is searching|for a funny picture...",
    0x078E22: "{04DA}...|No, please let me call you Master.",
    0x078E3D: "You received {05C018}.|", 0x078E4B: "Request No.15 solved!", 0x078E5E: "Reward: 4000 Gald.|",
    0x078E76: "This is the training hall for ukiyoe artists.|In all things, the path of training is hard.",
    0x078EA6: "This is the Manga Training Hall.|A manga that's fun, even on an empty stomach.|"
              "A manga that's even more fun|on a full stomach.|That is what we aim to make.|"
              "In all things, the path of training is hard.",
    0x078F10: "...What is it, zamasu?|...'Pay the rent'?|Ho ho ho...|Why, oh why, oh why, zamasu?|"
              "Why should I pay my rent|to a child who isn't cute, and silly,|and always butting in, zamasu?|"
              "I'm a merchant, zamasu!|I'm very proper about money, zamasu.|"
              "I merely forgot to pay the rent, zamasu!|...But you see, zamasu...|"
              "I can't hand over my precious money|to a child who isn't cute, and silly,|and always butting in, zamasu!|"
              "If the owner really wants the rent,|they can come and get it, zamasu!",
    0x079013: "I'm a merchant, zamasu!|I'm very proper about money, zamasu.|"
              "I merely forgot to pay the rent, zamasu!|...But you see, zamasu...|"
              "I can't hand over my precious money|to a child who isn't cute, and silly,|and always butting in, zamasu!|"
              "If the owner really wants the rent,|they can come and get it, zamasu!",
    0x0790B7: "...What is it, zamasu?|The owner of the house isn't coming?|Then I won't pay, zamasu!|"
              "I can't hand over my precious money|to a child who isn't cute, and silly,|and always butting in, zamasu!|",
    0x079123: "...What is it, zamasu?|",
    0x07912E: "{04C007} is staring hard at the costume.|",
    0x079149: "Yeeeek!|You are a great merchant, sir!|",
    0x079162: "Please forgive me, zamasu!|I'll pay the money, zamasu!|3500 Gald!|Here! That's all of it, zamasu!|",
    0x079195: "{04C007} paid the money in a great hurry,|and then ran away...|Let's go to Valhalla Town and report.",
    0x0791CB: "Hmph! A merchant, zamasu!?|Well, so am I, zamasu!|If you're a merchant like me,|"
              "you must know how precious money is, zamasu!",
    0x07920B: "...Hmph!|I can't hand over my precious money|to a child who isn't cute, and silly,|"
              "and always butting in, zamasu!|",
    # the theater practice room
    0x079248: "A ninja is not the same as a warrior...|Our purpose is not to fight.|It is to gather information.|"
              "At times, we stay in a place for years...|and live there as one of the common people.|"
              "We live an entirely ordinary life.|...No one must ever see through us...|"
              "For that reason, we also train as actors.|...You, too...|"
              "have the power to become many things.|Will you train as an actor with us?|",
    0x079342: "Then learn these lines by heart...|The title is...|'A Moment at the Teahouse'.|",
    0x079372: "(Please note)|Real actors...|train their voices and their bodies...|They begin with the basics.|"
              "They do not start|with speaking lines right away.|",
    0x0793D4: "Life is a play.|And a play is life.",
    0x0793F6: "Oh, sir...|Welcome.|", 0x079409: "Yeah, I'm back again.|",
    0x079415: "Lovely weather today, isn't it?|", 0x079428: "Not a single cloud in the blue sky, eh?|",
    0x079442: "What will you have, sir?|", 0x079450: "Give me some tea.|And three steamed buns.|",
    0x07946A: "Hee hee... You do have a sweet tooth, sir.|",
    0x079485: "Yeah, the buns here taste so good!|",
    0x07949C: "Now then! Give it a try.|",
    0x0794AE: "{03D9}1: Please show me again{01}2: I'll try it",
    0x0794DB: "{03D9}1: Yeah, I'm back again.{01}2: Oh, hello there.",
    0x079509: "{03D9}1: Not a single cloud in the blue sky, eh?|2: Yeah, nice weather.{01}I like a blue sky.",
    0x079554: "{03D9}1: Give me some tea.{01}And one steamed bun.|2: Give me some tea.{01}And three steamed buns.",
    0x0795A9: "{03D9}1: Yeah, the buns here taste so good!|2: Yeah, I just love the buns here!",
    0x0795DF: "Good! You did well.|But... How about this next one?|The title is...|'Nizaemon the Slayer'.|",
    0x079612: "(Please note once more)|When actors put on a play...|they do not always follow|the script word for word.|"
              "They may add a touch of their own...|"
              "Or they put the feelings,|or the flow of the play, first...|and change a line or two. (Ad lib)|"
              "...However...|here, please say the lines|just as they were given to you.|",
    0x0796CC: "You got the line wrong.|",
    # The player types some of these lines: they must hold the answers in quiz_answers.py word for word.
    0x0796D9: "Hey, you...|What are you?|", 0x0796F1: "Dunno...|",
    0x0796F9: "I can tell...|I can see 'death' behind you.|The smell of death|is all around you...|",
    0x07972E: "...Am I death?|",
    0x07973D: "Let's see... At the very least,|you're not 'human'...|If I had to say...|you're a man who gave up being human.|",
    0x079777: "I see...|",
    0x07977F: "Ooh, how scary...|I'll have you know...|I want to live a long life.|......|Hey, you...|"
              "How many people|have you cut down up to now?|",
    0x0797D1: "No idea.|",
    0x07990F: "Very good! You did well.|Then... How about this next one?|The title is...|'Samonji Sets Out'.|",
    0x079945: "(Please note for the third time)|A play is not only made of lines...|"
              "There are movements and feelings, too.|You speak your line while moving...|"
              "and with feeling...|and of course, without a mistake...|...Really now... It's very hard work...!|"
              "Watching it and doing it|are two very different things!|It is not easy to become an actor.|"
              "And as for voice actors,|who must act with nothing but their voice...|"
              "their gate, you could say,|is an even narrower one.|",
    0x079A27: "Must you... really go...?|", 0x079A3D: "(Laughing)|I will return.|",
    0x079A4D: "You say that, but...|We may never...|meet again...|",
    0x079A76: "(Sadly)|Sure we will...|",
    0x079A8D: "If... if you should die...|I intend to...|follow after you...|",
    0x079ABF: "(Angrily)|Never say that!|",
    0x079AD6: "But... but...|You're all alone...|and there are so many of them...|I want to believe...|"
              "No! ...I do believe...|But... but...|",
    0x079B28: "(Laughing), and yet (sadly),|and yet (angrily).|...Listen... I'll come back, no matter what.|"
              "So... there's no way you will die!|",
    0x079B74: "I'm sure of it... Forever...|I'll be waiting for you... forever...|",
    0x079BD7: "{03D9}1: Move right{01}2: Move down", 0x079BEB: "{03D9}1: Laughing  2: Angry{01}3: Sad",
    0x079C02: "I will return.|", 0x079C0C: "The movement, the feeling|or the line was wrong.|",
    0x079C2A: "You stopped halfway through the play.|",
    0x079C66: "{03D9}1: Face up  2: Face down{01}3: Face right  4: Face left",
    0x079CA1: "Sure we will...|",
    0x079D14: "{03D9}1: Move up  2: Move down{01}3: Move right  4: Move left",
    0x079D4F: "Never say that!|",
    0x079E07: "Laughter, sadness, anger...|Put all of these feelings in|at the same time...|"
              "{03D9}Now, the first half of the line?|1: ...Listen... You come back, no matter what.|"
              "2: ...Listen... I'll come back, no matter what.",
    0x079E82: "{03D9}And the second half of the line?|1: So... there's no way{01}you will die!|2: So... there's no way{01}I will die!",
    0x079EC9: "...Listen... I'll come back, no matter what.|So... there's no way you will die!|",
    0x079EFD: "The movement or the line was wrong.|",
    0x079F45: "I see...|Well, that will do!|",
    0x079F58: "And with that,|I would like to call it finished, but...|"
              "Last of all, I want you|to put on the Actor costume...|",
    0x079F8E: "Good! And now you are finished!|{04D9}... You did splendidly...|You are now a fledgling actor!|",
    0x079FC0: "(One last note)|For an actor,|life itself is training.|You are still young...|"
              "See all kinds of things,|meet all kinds of people...|and gather many experiences.|"
              "Always feel like a fledgling,|and never forget how you began...|",
    0x07A046: "I give you this!|",
    0x07A056: " is now yours.|You received {05C025}.|You received {05C063}.|",
    0x07A07B: "Request No.25 solved!", 0x07A08E: "Reward: 6000 Gald.|",
    0x07A0A6: "Hmm, you do look like an actor, but...|At this rate...|they will call you a ham!|"
              "You still need more training.|Training never comes to an end!|",
    0x07A101: "It's no good just having it.|Put on the Actor costume!", 0x07A11F: "Don't you have the Actor costume?",
    0x07A132: "Practicing for a play|is very hard work...",
    # the spirit training hall: which traits make which personality (the names are the ones on the status page)
    0x07A148: "All that your eyes can see.|All of it is not there.|And yet... all of it is there.|"
              "Do not be fooled by shadows...|Look at the truth...",
    0x07A192: "{03D9}Know your own heart...{01}1: {04D9}  2: {04DA}",
    0x07A1AE: "{03D9}1: Star  2: Hero{01}3: Worrier", 0x07A21F: "{03D9}1: Lover  2: Charming{01}3: Glamour",
    0x07A2AD: "{03D9}1: Softie  2: Kooky{01}3: Dreamer", 0x07A320: "{03D9}1: Mousy  2: Rascal{01}3: Dreamer",
    0x07A3AE: "{03D9}1: Gentle  2: Mock{01}3: Yes Man", 0x07A425: "{03D9}1: Sulk  2: Bossy{01}3: Gentle",
    0x07A4B1: "{03D9}1: Bossy  2: Brawl{01}3: Rash", 0x07A523: "{03D9}1: Beauty  2: Gal{01}3: Klutz",
    0x07A5B1: "{03D9}1: Klutz  2: Sulk{01}3: Smiler", 0x07A624: "{03D9}1: Handful  2: Imp{01}3: Worrier",
    **{at: "'%s' is made of...|%s and %s.|" % words for at, words in (
        (0x07A1CA, ("Star", "Honest", "Funny")), (0x07A1E6, ("Hero", "Honest", "Passionate")),
        (0x07A201, ("Worrier", "Dark", "Kind")), (0x07A23C, ("Lover", "Honest", "Caring")),
        (0x07A257, ("Charming", "Honest", "Playful")), (0x07A273, ("Glamour", "Playful", "Charming")),
        (0x07A2CA, ("Softie", "Passionate", "Kind")), (0x07A2E8, ("Kooky", "Dark", "Curious")),
        (0x07A303, ("Dreamer", "Honest", "Curious")), (0x07A33D, ("Mousy", "Honest", "Charming")),
        (0x07A358, ("Rascal", "Playful", "Mean")), (0x07A375, ("Dreamer", "Honest", "Curious")),
        (0x07A3CB, ("Gentle", "Funny", "Kind")), (0x07A3EB, ("Mock", "Funny", "Dark")),
        (0x07A406, ("Yes Man", "Funny", "Passionate")), (0x07A441, ("Sulk", "Honest", "Mean")),
        (0x07A45B, ("Bossy", "Caring", "Curious")), (0x07A477, ("Gentle", "Playful", "Caring")),
        (0x07A4CD, ("Bossy", "Kind", "Curious")), (0x07A4EA, ("Brawl", "Passionate", "Dark")),
        (0x07A506, ("Rash", "Passionate", "Curious")), (0x07A53F, ("Beauty", "Charming", "Curious")),
        (0x07A55D, ("Gal", "Charming", "Caring")), (0x07A577, ("Klutz", "Playful", "Curious")),
        (0x07A5CE, ("Klutz", "Funny", "Curious")), (0x07A5ED, ("Sulk", "Honest", "Dark")),
        (0x07A606, ("Smiler", "Honest", "Kind")), (0x07A641, ("Handful", "Mean", "Curious")),
        (0x07A65F, ("Imp", "Charming", "Mean")), (0x07A67A, ("Worrier", "Mean", "Caring")))},
    # the costume rental
    0x07A762: "Well, well...|Guests from far away...|Now that you've come all this way...|"
              "wouldn't you like to try on|a rental costume, to remember us by?|Oh no, we won't take any money for it...",
    0x07A7C2: "These are the costumes of Japan.|Please, try them on.|",
    0x07A84A: "{04D9} and {04DA} borrowed the costumes.|",
    0x07A861: "Oh! They suit you very well indeed!|",
    0x07A875: "How was it?|Will you remember it?|",
    0x07A88A: "Here is a notice, after a long while.|These are only rental costumes,|to remember a visit by.|"
              "They cannot be carried with you as items.|So you cannot wear them in battle.|",
    0x07A981: "How was it?|Will you remember it?|Hear once more|how to see yourselves in the costumes?",
    0x07A9EE: "There was a scroll inside.|You who would fight, jump down!|All others, begone from here!|",
    # the animal statues
    0x07BA10: "Do your best, oink!", 0x07BA18: "Glad you came, quack!", 0x07BA20: "Go on up the stairs, woof!",
    0x07BA2C: "This is the very top, meow!",
    0x07BE00: "Please do not forget your free hearts.|Like the wind, like the clouds...|"
              "Now, let me send you on your way out of this valley.|",
    0x07BE42: "The Crest of Wind began to shine.|", 0x07BE73: "You found a Tia flower.",
    0x07BECE: "Here, this is for you, usausa!|", 0x07BF1E: "Bye bye, usausa!|",
    # bank 20: Tortis Village
    0x080001: "This is Tortis Village.|Three of the Time Warriors live here:|Cless, Chester and Mint.|"
              "Two years have passed|since the three of them came back here.",
    0x08004D: "{03D9}Tortis Village", 0x080056: "{03D9}Tom's House", 0x08005E: "{03D9}Food Shop{01}'Fork'",
    0x08006D: "{03D9}Item Shop{01}'Bruce'",
    0x080099: "Don't you go wasting food!|", 0x0800A8: "Welcome.|",
    0x0800B3: "It's marking the time.|Tick, tock...",
    0x080105: "Oh, no! Don't you peek!|...Well, a box wouldn't say that, of course.",
    0x080141: "It's a table.",
    0x08018A: "I don't have a dad or a mom.|But I have Miss Mint,|so I'm not lonely at all!|"
              "...Did you come here|so Miss Mint can look after you, too?",
    0x0801D6: "This village was destroyed once.|It was attacked... by the Black Knights.|...It was a terrible thing.|"
              "Everyone who was in the village|was killed, every last one...|And the buildings were left in ruins.|"
              "I was away at my daughter's house,|so I didn't die with them...|"
              "But... my grandchildren...|......|If this village is back on its feet again,|it's all thanks to Cless.|"
              "So, to honor Cless...|some say we should name this village|after his father...|"
              "We'd call it 'Miguel'.|",
    0x0802E4: "There's a lovely girl|in this church, you know.|"
              "She's kind and modest,|but she has a good head on her shoulders...|"
              "Oh, I'd just love|to have her marry my grandson.|...Mind you, he's only twelve.",
    0x08034D: "There used to be a general store here,|by the name of 'Gori'...|"
              "The owner was an old man called Gori,|and he loved to look after people...|"
              "He worried most of all|about Chester and his sister Ami.|"
              "The old man was an orphan,|just like those two...|So I guess they never felt|like strangers to him.|"
              "But the old man is dead now, too.|...These days, someone from out of town|runs the shop.",
    0x08040E: "If you want Cless and Chester,|they live in that house over there.|"
              "Chester's teaching me|how to shoot with a bow!|...I guess you could call me|his favorite pupil!",
    0x080464: "Hey... you know...|It's silly to even call this a case, but...|For me, it's quite a big one.|"
              "My pet, a bush baby, ran away.|And on top of that,|I hear he's been causing a lot of trouble.|"
              "I want to bring him home,|but he's just so quick...|"
              "Could you maybe...|bring him home for me...?|",
    0x08051D: "Oh... you'll bring him home for me?|Um, well... That pet of mine...|"
              "I hear he often steals food|from the food shop...|"
              "I'm so ashamed that I can't show my face there...|Will you two... go and have a look?|",
    0x08058F: "My pet ran away, and I hear...|he's been stealing food|from the food shop...|"
              "I'm so ashamed that I can't show my face there...|Will you two... go and have a look?",
    0x080616: "...You caught him for me?|", 0x080625: "Bad Ponta!|It's all because you're so naughty...|",
    0x080640: "...Then again,|I have no right to scold him...|Mom gave me a really good scolding, too...|"
              "When you keep a pet...|the owner has a duty, too.|I know that now, all too well.|"
              "...It hurts.|Yeah, it really... hurts.|...Please, take this.|",
    0x0806C9: "You received {05C022}.|", 0x0806D7: "Request No.19 solved!",
    0x080701: "When you keep a pet...|the owner has a duty, too.|I know that now, all too well.|"
              "...It hurts.|Yeah, it really... hurts.|",
    0x080749: "Our pet Ponta has troubled so many people...|We'll have to go around|and say sorry to all of them...|"
              "And of course,|I'll make Tom say sorry, too.|It's not just the pet.|The owner needs some training, too.",
    0x0807AC: "Uwaah!|It's him! He's here again!|",
    0x0807C1: "Honestly! Tom's pet|is always up to no good...|I'm not selling half of what I used to!|"
              "Won't somebody please|catch him for me...?",
    0x080806: "The bush baby ran away!|",
    0x08081A: "The bush baby's speed: {06E806}!|{04D9}'s party's best speed: {06E803}!|",
    0x08084A: "You caught him!|", 0x080854: "He got away from you!|",
    0x080862: "The bush baby Ponta|is behaving himself.",
    0x08087E: "Hello there!|My name is Thomas.|Won't you stay and listen|to a little fairy tale?",
    0x0808AA: "Oh, is that so...!|Well then... (ahem)...|......|",
    0x0808CB: "......|How did you like it?|'Do not rely on others,|even when you are in trouble.'|"
              "'Be careful to lock your doors.'|It's a fine tale,|with lessons such as these.|"
              "In my family, it has been handed down|from parent to child.|",
    0x080942: "Oh! Hello there!|",
    0x08094E: "{03D9}1: Show the gold buttons{01}2: About Usapyon",
    0x08096F: "Oooh!|You have {06E803} gold buttons!|You have shown me something wonderful!|",
    0x08099F: "Please take this.|",
    0x0809A9: "You received {05C039}.|You received {05C051}.|",
    0x0809CE: "You received {05C037}.|", 0x0809E6: "You received {05C026}.|", 0x0809FE: "You received {05C008}.|",
    0x080A16: "You received {05C013}.|",
    0x080A24: "You handed Thomas the 13 gold buttons.|",
    0x080A42: "These... These gold buttons...|You're giving me all of them?|PRESENT... FOR... ME...|ARE... THEY?|"
              "R R R R R R R R...|R R R... REALLY?|Oooooooooooooh!|Ooooooooooooooooooooh!|",
    0x080AB9: "Yippee! Yippee!|Toot toot toot! Clap clap clap!|I've been a prisoner of the world of fairy tales|"
              "for 41 years now.|Poem, poemer, poemest!|They're here! They're finally here!|"
              "Every collector dreams of them!|(Drooling all over the place)|"
              "Ahh, it was one winter's day,|many, many years ago...|My mother told me the story of Usapyon...|"
              "'Is Usapyon real?' I asked her.|And ever since that day...|I've been chasing after Usapyon.|"
              "That's life, too!|And so is that!|Maybe it's life!|I'm sure it's life!|O phantom of my youth!|"
              "No, you are not a phantom any longer!|Now the gold buttons|are truly in my hands!|"
              "Ahh! I have no words|to thank you!|",
    0x080C1A: "...And so!|I'll put what's in my heart|into a song!|"
              "Please listen to your very own theme song,|written by me!|",
    0x080C5E: "Request No.29 solved!", 0x080C71: "Reward: 10000 Gald.|",
    0x080C8A: "But what was Usapyon, in the end...?|No! It's good to have|"
              "some mysteries in this world!|That's what dreams, romance|and fairy tales are all about!|",
    0x080CE4: "They say that there are 13 gold buttons in all.|",
    0x080D00: "Will you listen to the theme song|that I wrote for you?",
    0x080D1E: "{03D9}1: Where is she?|2: What is she like?|3: The story, once more|4: The Usapyon you caught|"
              "1: Where?  2: What like?{01}3: Story  4: Caught",
    0x080D76: "If you go once more|to a dungeon you've already been to...|"
              "you may make a new discovery there...",
    0x080DAD: "Hm... I think she must be|in some dungeon or other...",
    0x080DCD: "They say that Usapyon|looks like a girl...|But is she a spirit or a monster?|Nobody knows what she really is.|",
    0x080E0E: "They say she's very timid,|and runs away at once.",
    0x080E28: "Long, long ago...|in a certain place...|there lived a hardworking costume maker.|"
              "One day, the king...|gave him an order.|'Make me a costume by tomorrow.'|"
              "The costume maker worked with all his might,|but it seemed that he would never finish.|"
              "The costume the king had asked for|was a very special one,|and it took a lot of work.|"
              "Perhaps he was tired|from working day after day, too...|"
              "The costume maker began to nod,|and he fell asleep.|"
              "In the middle of the night,|he heard a voice outside the window...|It was the voice of a little girl.|"
              "'Buttons... buttons...|Pretty buttons...'|'Shiny gold buttons...|How pretty they are...'|"
              "To the costume maker,|the voice was like a lullaby.|And before he knew it,|he had fallen asleep again.|"
              "......|And then, the next morning...|When the costume maker woke up|"
              "and looked at the costume he was making...|......|there it was...|exactly as it had been last night,|"
              "not changed one bit.|Oh, what a letdown...|Life isn't that easy.|......|......|"
              "No... that wasn't quite so.|The gold buttons he had for the special order...|"
              "All of them were gone!|Usapyon had carried them off.|And thanks to that...|"
              "the costume maker got|a terrible scolding from the king, they say.|"
              "...And he lived unhappily ever after.|...Unhappily ever after.|",
    0x0810B7: "By the way,|my other name is Fancy Thomas...|I'm 'the Man Who Loves Fairy Tales'!|"
              "...Do you see now?|I want to see the buttons|from the tale of the gold buttons!|"
              "If you find any for me,|I'll give you a fitting reward.|",
    0x081148: "Oh, is that so...!|The gold buttons|belong to Usapyon.|"
              "They say that Usapyon|looks like a girl...|But is she a spirit or a monster?|Nobody knows what she really is.|",
    0x0811B2: "But they say she's very timid,|and runs away at once.|",
    0x0811D1: "(The places where you caught Usapyon)|",
    0x0811EA: "The Witch Tower.|", 0x0811F3: "Wind Valley.|", 0x0811FA: "The Fire Cave.|",
    0x08125C: "You haven't caught her yet.|",
    # the theme song of Thomas
    0x08126C: "'Warrior of Love,|Bunny Hunter {04D9}!'|",
    0x081281: "In search of fairy tales!", 0x081291: "He runs across the land!", 0x0812A1: "Who? Who is that man?",
    0x0812AF: "Oh, yeaaah!", 0x0812B8: "Seek the fairy tales! Yes! Fly across the sky!", 0x0812D4: "Who is he?",
    0x0812DD: "Yeaaah!", 0x0812E3: "To look for Usapyon!", 0x0812F1: "That's what he was born for!",
    0x0812FF: "A nice, nice guy!", 0x08130B: "Now! Now, now, now, now!",
    0x08131F: "Chase her! Find her! Catch her!",
    0x08132F: "For a bunny, he'd even split the universe in two!",
    0x08134A: "Oh! Ohh, his name is...!", 0x081358: "Hot blood! Fighting spirit!", 0x081364: "Bunny Hunter {04D9}!",
    0x081373: "(Repeat)",
    # Tortis: the church and Chester's archery class
    0x083033: "It's a holy symbol.", 0x083040: "It's a holy table.", 0x08304D: "It's a holy chair.",
    0x08305A: "When I'm singing...|I feel as if my heart becomes clear...|",
    0x083082: "I'll do everything that I can.",
    0x08309F: "Chester is a wonderful archer.|Lately, he's been teaching girls|as well as boys...|"
              "And some of those girls|are better with a bow than the boys.|Come to think of it...|"
              "The highest class of archer costume|is the Sniper, which only girls can wear.|Isn't that right?|",
    0x08315D: "A whole planet...|or even just one continent.|For only a few people|to decide where it should go...|"
              "For only a few people to think|that they carry it on their shoulders...|"
              "That may be a very arrogant thing.",
    0x0831D1: "The skills Cless uses|are from the Albane school.|It's not just swordplay.|"
              "Some of it is closer to fist fighting.|I guess you could call him|a fighting swordsman...|"
              "Only those who have trained|their heart, body and skill...|can ever master it.|",
    0x08326E: "Cless is out right now.|Come back again later.",
    0x083295: "They say that children grow up|even without parents...|But whether you're related by blood or not...|"
              "somebody has to show children the way.|We hope that we can become|the kind of grownups who do that.",
    0x083304: "Huh? Did you come to see Miss Mint?|She's out right now.|We're looking after the house.",
    0x083336: "Heh heh heh heh...|I bet she's on a date.|",
    0x08334B: "Miss Mint is teaching us|how to sing...", 0x083368: "She's so nice...|I think I'm falling in love...",
    0x08337F: "La, la, laaa!|This is fun!",
    0x08338E: "Miss Mint is such a good singer...|I guess you'd call her a real diva...|",
    0x0833D8: "Chester and Arche...|Do they get along well or not?|I really can't tell...|"
              "I hear Arche has wandered off|on a trip again somewhere...|"
              "She calls herself a little witch, but...|I'd say... she's more of an idler.|",
    0x08347E: "Listen, listen!|My sister hit the target more often than I did.|"
              "But my arrows were closer to the middle!",
    0x0834BD: "My children are learning archery|from Chester, you see.|My daughter was the first to start, but...|"
              "lately, my son sees her as his rival.|And my daughter, for her part...|"
              "just can't get enough of|getting better and better.",
    0x083542: "{03D9}The Headman's House",
    0x08396C: "{03D9}You fell into a pitfall!|...Or so it seemed.", 0x083989: "{03D9}A bamboo spear came flying!|...Or maybe not.",
    0x0839A4: "{03D9}The floor gave way,{01}and you fell into a pond!|...It could have happened.",
    0x0839C4: "A picture of a rising dragon.",
    0x083E5D: "Trust no one!|Doubt everything you see!|",
    0x083EA5: "A big chair.|It makes you feel as if you had grown very, very small.",
    0x083ECA: "A big desk.|It makes you feel as if you had grown very, very small.",
    0x083EFE: "O sinful one...|Come to know the hearts of people...|Grant ten of their wishes.|",
    0x083F98: "Of all the costumes there are,|you now have {06E429} kinds.|",
    0x083FB0: "The kinds you do not have|number {06E42B}.|",
    0x083FC6: "You have every costume there is.|",
    # bank 21: Olive Village and the circus
    0x084001: "{03D9}Olive Village", 0x084009: "{03D9}Item Shop{01}'Tenderloin'", 0x084019: "{03D9}The Fisherman's House",
    0x084027: "{03D9}Arisa's House", 0x084030: "{03D9}Village Meeting Hall", 0x08403E: "{03D9}Circus Troupe's Lodgings",
    0x08404F: "{03D9}Food Shop{01}'Sirloin'",
    0x084088: "It's delicious!|",
    0x08411E: "This is Olive Village.|It's an oasis in the desert!|But it's really, really hot here...",
    0x084145: "Do you know the Witch Tower?|They say a strange girl lives there.|"
              "Want to know the password|to get into that tower?",
    0x08418B: "'Cute and pretty,|and oh so lovely!'|(Say it like a little witch.)|...That's how it goes.|Weird, isn't it?|",
    0x0841E9: "If you don't say the password,|they won't let you in.|",
    0x084204: "What was the girl|in the Witch Tower like?|",
    0x084220: "...I often think about it.|Neither animals nor plants...|can live without water.|"
              "Water is the source of all life.",
    0x084261: "I sell eggs, here in Olive Village.|Wouldn't you like some eggs?",
    0x084282: "...Oh, no!|It's so hot|that they've turned into boiled eggs!|",
    0x0842A4: "The eggs had a rather... DANGEROUS smell...|{04D9} decided not to take any.|",
    0x0842D3: "Little {04DA}... Little {04D9}...|You're both still so small,|and yet you work so hard. How wonderful!|"
              "You two are good at everything...|My child can't even make a meal.",
    0x084338: "Oh, are you friends of Arisa's?|She's in the house.|",
    0x084359: "The circus is in the village right now, but...|I can hear a lion roaring...|"
              "The lion... won't get out, will it?|It won't bite anyone, will it?",
    0x0843A4: "The circus was a lot of fun!|But I'm still scared of lions...",
    0x0843D3: "Hello!|I... I've only just come to this village.|It's hot here, but...|"
              "everyone's so cheerful. It's a good place.",
    0x08440D: "...What is it?|Oh, it's Grandma's special pie!|I love this pie!|......|...Um...|"
              "I'd like you to take this letter|to my grandma.",
    0x084460: "You took the letter.|",
    0x08446F: "Did you take the letter|to my grandma?", 0x084484: "I can't wait to go and see Grandma!",
    0x08449D: "...Tell me, you two.|What does the word 'fishing' mean to you?|",
    0x0844BD: "1: The fish you catch look tasty.|2: Taking it easy by the water.|"
              "3: Nothing but waiting.|4: Tell us what you think.|"
              "{03D9}1: Tasty  2: Take it easy{01}3: Waiting  4: And you?",
    0x08451F: "...So that's all it means to you.|You two know nothing at all|about how deep fishing really is.|",
    0x0846A4: "Hey there!|Have you come to fish again?",
    0x0846B7: "To land a big one,|you need patience and concentration!|",
    0x0846D5: "...What's the matter?|What!|You caught HIM!?|",
    0x0846F2: "You handed over the fish print.|",
    0x084703: "WOOHOOO!!!|...Er... (ahem)!|Now, this 'woohoo'...|is the shout you give|when you land a big one...|"
              "It's a proper, time honored custom.|Every fisherman knows that!|Anyway, that was a great feat!|"
              "So, what about him...?|I see... You let him go again...|Then the day may come|when you fight him once more...|"
              "I'd better not sit around, either!|...But first,|let me give you something to celebrate!|",
    0x0847F6: " is now yours.|",
    0x084801: "Request No.4 solved!", 0x084813: "Reward: 750 Gald.|",
    0x08485A: "...You know, there's something amazing|in the oasis of this village.|It's a gigantic fish!|"
              "If you two have an interest in fishing...|why don't you give it a try?|We'll have a fishing contest!|"
              "Of course, I mean to be|the one who lands him...|"
              "But the more fishermen there are,|the merrier!|",
    0x084905: "Good! Then I'll lend you what you need!|You can use the same tackle as I do.|"
              "Near the food shop, there's a spot|where only I do my fishing.|That's the place to be.|",
    0x084961: "You came to the fisherman's private spot.|Let's start fishing.|",
    0x084987: "{03D9}{04D9} is dressed as a fisherman.|That should make fishing a breeze!|"
              "...But then, there are days|when you don't catch anything...|Patience, patience...|",
    0x0849D9: "......|Quite some time has passed.|Let's pull up the line for now.|...Something took the bait.",
    0x084A10: "...Oh! Something is on the hook!|You pull it up in one go!|",
    0x084A30: "......|Some water weeds are dangling there...|",
    0x084A68: "Too bad...|It was only a small one.|",
    0x084A78: "Whoa!!!|What a mighty pull!|",
    0x084A8A: "...The line was cut.|But the shadow you just saw...|That had to be... the monster fish...",
    0x084ACF: "WOOHOOO!|This is amazing!!!|Let's make a fish print of him.|",
    0x084BD9: "My husband just loves fishing.|He's close to nature, he has his fun...|I think that's really wonderful.|"
              "He doesn't gamble, he doesn't drink,|and he's a serious man.|"
              "As a husband,|I have no complaints about him at all.|...But...|"
              "when he wanted to name our child|after a fish...|I was dead against it.|Oh yes, I certainly was!",
    0x084C83: "Dad is teaching me all about fishing!|But... I've never fished in the sea yet.|"
              "I want to try that someday.|Oh, that's right... Talking of the sea...|"
              "Do you know the costume|for men of the sea?|"
              "I bet just wearing it|makes you better at fishing.",
    0x084D19: "How do you do, everyone?|I... am the head of this troupe.|My name is Berobon.|"
              "Now, the thing is...|We're about to put on a show in this village,|but we have a few slight problems.|"
              "So I was thinking that perhaps...|you might be so kind|as to give us just a little help.|",
    0x084DC0: "Now, as for these problems...|",
    0x084DDC: "Marie, our dancer,|collapsed from the heat...|",
    0x084DF6: "Then our animal trainer|left us over some trifling quarrel...|",
    0x084E19: "Now there is only Dan,|who looks after the animals.|",
    0x084E35: "And on top of that, John the clown|broke his leg while practicing.|",
    0x084E54: "And therefore...|we are short of a dancer,|an animal trainer and a clown.|"
              "...These are only trifling problems,|to be sure...|But they do get slightly in the way|of the Berobon Circus show.|"
              "I hear that you two|can do all sorts of things.|"
              "So I would like you to fill in|for these three. It's really quite easy!|"
              "Of course, for that, you'll have to take|a few small lessons...|Oh, only very small ones.|"
              "When you've had a lesson|from every one of them,|please come and tell me.|Well then, good luck.|It's really quite easy.|",
    0x084F6E: "Did all three of them give you their OK?",
    0x084F7F: "You still need an OK from Dan and John.", 0x084F91: "You still need an OK from Marie and John.",
    0x084FA4: "You still need an OK from John.", 0x084FB2: "You still need an OK from Marie and Dan.",
    0x084FC4: "You still need an OK from Dan.", 0x084FD1: "You still need an OK from Marie.",
    0x084FE0: "So all three of them|have given you their OK.|Then let's bring in the audience.|"
              "Everybody, please get ready|for the show.|",
    0x085031: "My, my, that was wonderful!|Thanks to your help,|our troupe made a lot of money!|"
              "...I mean... we were a great success!|It was really quite easy,|just as I told you at the start, wasn't it?|"
              "......|...It was a bit hard?|...I understand.|Please take this. (With great reluctance)|",
    0x0850C5: "You received {05C02E}.|You received {05C04B}.|",
    0x0850E0: "Request No.7 solved!", 0x0850F2: "Reward: 1000 Gald.|",
    0x08510A: "Thanks to your help,|our troupe was a great success!|"
              "Why don't you just stay on|and join the Berobon Circus?|......|...No?",
    0x085153: "Ladies and gentlemen!|Moms and dads!|Thank you for waiting so long!|"
              "The Berobon Circus show|in Olive Village now begins!|First, a DANCE by {04DA}!|Dance! Daaance!|",
    0x0851BF: "Yeaaah! I'm on a roll now! NEXT!!!|Cute little animals|will do funny tricks for you!|"
              "It's no trick, they really will!|Here's {04D9}, the animal trainer!|Let's gooo!|",
    0x085222: "ROOOAR!!!", 0x08523A: "Whimper... whimper...",
    0x085261: "Thank you, thank you!!!|On to the next one, then!|{04DA} and {04D9}|will do their acrobatics!!!|",
    0x08528F: "Whoa! (Clap, clap, clap)|Yeaaah!|Thank you, everybody!|Thank you!!!|...Oh, I'll be taking the tips!|",
    0x0852CE: "Ohhh... My head hurts...",
    0x0852E1: "{04DA}'s dance is good to go. It's OK.",
    0x0852F2: "What! You lost the {05C047}?|...Then we'll have to do|the lesson all over again...",
    0x085320: "The heat in this village|has really knocked me out...|My head... hurts...|"
              "I'm sorry...|that I have to teach you lying down...|Well then, shall we begin?|Are you ready?|",
    0x08537D: "Now, one and two! One and two!|", 0x08538F: "Up and down! Up and down!|",
    0x0853A1: "Now float like a butterfly!|", 0x0853B1: "And kick, kick like a bee!|",
    0x0853C1: "There we go! The dance of the chicks!|Stick out your bottom, nice and cute!",
    0x0853E2: "Raise both hands!|And around and around...",
    0x0853F8: "Ooh! Ah! Ooh! Ah!|Mind where you're looking!",
    0x085414: "As if beams of light|came shooting from your eyes!|And now, now, spin around,|and strike a pose!|",
    0x085445: "......|......|...Just perfect.|Your dance is OK now.|Please take this with you.|",
    0x085477: "You received {05C048}.|",
    0x085485: "The heat in this village|has really knocked me out...|My head... hurts...|"
              "I'm sorry...|that I have to teach you lying down...|",
    0x0854ED: "......|You're doing well, but...|How should I put it...|I'd like your movements|to be just a bit sharper.|",
    0x085525: "Go and train as a dancer|a little more.",
    0x085542: "The heat in this village|has really knocked me out...|My head... hurts...|",
    0x08556C: "...Oh? You're the girl|who will dance in my place?|I see... Then...|you have to wear the {05C047}.",
    0x0855A0: "That was a really good dance.",
    0x0855AF: "I'll be dancing at the next place.|And my dance won't lose to {04DA}'s!",
    0x0855D2: "Oh, dearie me...|What's gonna happen to us now...",
    0x0855E9: "{04D9} and Jumbo are friends now.|It's all OK.|"
              "Do ya like Jumbo...|as much as ya like {04C009}?",
    0x085620: "Well, I never...|Ya went and lost... the {05C024}...|Then we gotta... do it all over again...",
    0x08565B: "How's it goin', lad?|",
    0x08566A: "{04D9} told him what he felt.|Dan looked deep into {04D9}'s eyes...|",
    0x08569A: "Good, good.|Ya understand it real well, lad.|You and Jumbo are friends now.|"
              "There's all kinds o' ways|to teach an animal tricks.|Ya can scare it to make it obey...|"
              "Or ya can feed it treats to make it obey...|But the best way... is to be friends...|"
              "Animal or person, it don't matter.|Ya gotta trust each other.|I can leave Jumbo to ya, lad...|"
              "Hey, lad... No, {04D9}...|......|{04D9}... this is for ya.|",
    0x0857A2: "You received {05C02A}.|",
    0x0857B0: "How's it goin', lad?|......|...Well, ya know...|You and Jumbo...|ain't friends yet, lad.|"
              "Animals know right away...|if ya're strict 'cause ya love 'em...|or if ya're only bein' strict.|"
              "Ya can't get an animal to follow ya|just by bein' strict.|A little bit more...|"
              "I think ya should train a bit more|as an animal trainer.",
    0x08586A: "So, ya know, ya gotta wear|the {05C024}...|Oh, and the {05C025} is no good...",
    0x085892: "{04DB} is a funny one.",
    0x08589E: "Jumbo has taken a likin' to ya both.|Do ya like Jumbo...|as much as ya like {04C009}?",
    0x0858D7: "I'm Dan.|And this here is Jumbo, the lion.",
    0x0858F2: "Hey, lad... Do ya like animals?|And I don't just mean beasts.|Birds or fish are fine, too.|",
    0x085927: "Ya see, the animal trainer|we had before...|had a fight with the boss, Mr. Berobon,|over his pay...|"
              "'You crooked boss!' he said,|and then he was gone...|Me, I just look after the animals.|I love 'em, but...|"
              "teachin' 'em tricks...|just ain't my kind o' thing...|And anyway, when I...|"
              "gotta do somethin' in front o' people...|I get all nervous...|and slower... and slower...|"
              "So, lad... I want ya...|to be the animal trainer.|"
              "The little lass|is gonna do the dancin'...|So you're the one|who'll be the trainer, lad...|",
    0x085A5F: "...What are we gonna do...",
    0x085A6C: "You're both OK now.|Do be careful, though.|...Don't you go breaking a leg.",
    0x085A93: "To do acrobatics,|you'll need the {05C028}.|What! You lost it?|"
              "...That's a problem...|We'll have to do it all over again.",
    0x085AD4: "OK, here we go!|Take a big jump!|Then spin round and round!|The Triple Kitty Somersault!|",
    0x085B08: "Good, very good!|You're both OK now.|Do be careful, though.|...Don't you go breaking a leg.|"
              "...Oh, that's right.|I'll give you this!|",
    0x085B4D: "You received {05C029}.|",
    0x085B5B: "Hmm... Not quite there yet?|It's dangerous unless the two of you|move as one.|"
              "Maybe you should train as an idler.",
    0x085B9E: "First of all...|you need to wear the {05C028}.|You're a team, so both of you have to.",
    0x085BCB: "You were both really great!|I mean it, that was good!|...I'm glad you didn't break a leg...",
    0x085BF6: "I'm getting out of shape.|I wish my leg would hurry up and heal.",
    0x085C15: "Ow, ow, ow...|Who'd have thought|that I would break my leg...|I'm John, the clown.|"
              "You know, the grand finale|of the circus is my act!|It's called...|the Triple Kitty Somersault!|"
              "You two aren't afraid of heights, are you?|You see, I want the two of you|to learn this act.|"
              "It's a clown act, so one of you|has to fall flat and make people laugh.|"
              "But the one who falls|really has the more dangerous part.|"
              "So take care that you don't get hurt.|Be serious about it, and then...|"
              "fall as flat as you can|and make everybody laugh.|",
    0x085D25: "I'd better clean the place properly...|Let's see, how many people|do I have to cook for...?",
    0x085D5C: "A circus is coming to this village soon!|...Will they bring animals, too?|I can't wait!",
    0x0863AC: "Rows and rows of difficult books.|Just what you'd expect in a scholar's house.|",
    0x0866F7: "{03D9}Ask Miraldo about 'troubled children'?",
    0x0866A2: "You received {05C06A}.|It shows you pictures and information|about the enemies you have fought.|",
    0x086713: "Children have all kinds of troubles...|And some of them|are so deep and so innocent|"
              "that grownups can't understand them.|Take {04D9}, for example...|If he is both very Dark and very Kind...|"
              "he might become a Worrier.|As for {04DA}...|If she is both very Mean and very Caring...|"
              "she might become a Worrier, too.|",
    0x086862: "(Here is a hint)|",
    0x087EB0: "Remember, 'a calm heart'!|And now, farewell.|",
    0x087F0F: "{03D9}Eek! You found me, pon!|", 0x087F23: "Here, this is for you, pon!|",
    0x087F71: "Bye bye, pon!|", 0x087F7C: "Ohh, that was scary, pon...|",
    0x087FB4: "Eek! Me run away, too, pon!", 0x087FC6: "Eek! So scary, pon!|Run away, pon!",
    # bank 22: Valhalla Town
    0x088001: "{03D9}Valhalla Town",
    0x08800A: "Did you see... something just now?|Could it have to do|with where {04C007} has gone?|",
    0x08803A: "{03D9}House of a Rather Odd Man", 0x088051: "{03D9}Arkadina's House",
    0x08805F: "{03D9}Calypso's House", 0x088069: "{03D9}Rose's House", 0x088073: "{03D9}House of Pito the Craftsman",
    0x088082: "{03D9}{04C007}'s Old House", 0x08808E: "{03D9}{04C007}'s House",
    0x088097: "{03D9}Food Shop{01}'Birdie'",
    0x0880E9: "It's a fountain.|The water is clean and clear.",
    0x0880FC: "{03D9}1: Ask about {04C007}{01}2: I came to shop",
    0x088117: "He came to us, too.|That merchant called {04C007}...|"
              "'This shop is too small.|If you want to make more money,|you should turn it into a big shop.|"
              "I'll lend you the money for it.'|...That's the kind of thing he said.|"
              "But when I told him what I'd heard|about the item shop...|he was gone in no time.|"
              "I don't know where he went...|But I have a feeling|that he's not in this town anymore.|",
    0x0881E1: "We have all kinds of costumes here.|",
    0x088217: "{04C007}...?|Oh, that man who goes 'zamasu'.|He said something like...|"
              "'I'll show you a way|to stock up on the cheap.'|"
              "But I heard him out for a moment,|and then I showed him the door.|"
              "We think that quality is important here.|However cheap it may be,|if the food doesn't taste good...|"
              "the customers will run away|in the end.|...I hear that he went|to the costume shop after that.|",
    0x0882FA: "{03D9}1: Ask about the debt{01}2: I came to shop",
    0x088512: "{03D9}1: What about your copy?{01}2: I came to shop",
    0x08852E: "{04D9} spoke, doing his best {04C007} voice.|",
    0x088547: "A loan paper...|says the same on the borrower's copy|and on the lender's copy, zamasu.|"
              "If I changed only my own,|there would be no point, zamasu.|"
              "What about the borrower's copy, zamasu?|",
    0x088660: "A fire is burning in the hearth.|It won't burn you to a crisp,|and it doesn't count, either.",
    0x08870E: "It seems that nobody is home.|Where is {04C007}...?|",
    0x088732: "Who's there, zamasu!|How dare you just walk in here!|Get out, zamasu!|",
    0x088774: "Hm? ...What is it, zamasu?|Why are you glaring at me?|",
    0x088789: "{04D9} asked {04C007}...|about the item shop 'Eagle'.|",
    0x088808: "I'm... not a bad person, zamasu.|I only follow the rules as rules, zamasu.|"
              "And I do have the loan paper, zamasu.|",
    0x08885F: "...Children with nasty eyes like yours|should get out of here, zamasu!|",
    0x08887E: "Will you try to switch the loan papers?",
    0x08889A: "You switched the papers!|Let's go to the item shop 'Eagle'|and tell them!|",
    0x0888C1: "Who's there, zamasu!!!|",
    0x0888CB: "What! You switched the papers back?|Hooray!|",
    0x0888EB: "(Ahem)!|",
    0x08890A: "...This shop is mine,|just as this paper says, zamasu!|",
    0x088927: "Whaaat? What do you meeean?|Paper? What paaaper?|",
    0x088946: "Ho ho ho...|It's no use playing the fool, zamasu!|",
    0x088966: "Hey! {04C007}!|Take a good look at that paper!|",
    0x088981: "Ho ho ho ho...|What good is that now...|", 0x088996: "EEEEEEK!!!",
    0x08899F: "Ahahahaha! ...Did you see|the look on {04C007}'s face!|",
    0x0889BA: "Thanks to you,|we don't have to give up our shop!|Thank you!|",
    0x0889D8: "You received {05C01A}.|You received {05C01B}.|",
    0x0889F3: "Request No.22 solved!", 0x088A06: "Reward: 2000 Gald.|",
    0x088A31: "Welcome to Valhalla,|the town of water and flowers!|Hee hee... Didn't that sound|"
              "just like a tour guide?|I just love this town!",
    0x088A72: "My, my, what a fine town|this has become...|When I was a child...|"
              "the name 'Valhalla'|sounded like a bad joke...",
    0x088AB3: "Long ago, I lived with a certain woman...|She loved me...|and I loved her, too...|"
              "...But I ran away...|I couldn't make her happy...|She had a father who was disabled...|"
              "and a younger brother|who was a notorious troublemaker...|"
              "None of it was her fault,|and still I ran away.|...I'm a coward.|"
              "I regret it...|I've regretted it for years...|for decades...",
    0x088BAC: "My husband is usually|a quiet, timid man, but...|when he drinks, he speaks ill of people,|"
              "and gets violent...|People say, 'He's a good man,|as long as he doesn't drink.'|...But...|"
              "put it the other way around.|He drinks and turns into a bad man...|"
              "Doesn't that mean|he's not a good man at all?|"
              "You never know|what people are really like...",
    0x088C6A: "Why...?|When you swing a bucket around really hard,|why doesn't the water spill out?|"
              "How...?|How can you weigh a flame?|How far...?|"
              "If you went straight up into the sky,|where would you end up?|"
              "...The world is so full of mysteries...",
    0x088DCA: "{03D9}It's Granny's costume magic!|I'll remake your costumes for you!|",
    0x088DED: "Making clothes for 350 years!|Remember the name 'Albatross'!",
    0x088E31: "{03D9}Ask Pito to make a crystal ball?",
    0x088E4F: "A crystal ball?|Sure... but where's the crystal?|Oh, you brought it along.|......|......|"
              "Here you go. One crystal ball.|Oh, I made two of them,|so take 'em both!|"
              "Balls always come in twos, right?|Just kidding! Gah ha ha!|",
    0x088EC8: "You got two crystal balls.",
    0x088EDF: "A crystal ball?|Sure... but where's the crystal?|I can't make anything|if I've got nothing to make it from.",
    0x088F10: "Bang, bang, bang...|I'm a craftsman!|I'll gatch a lady's heart, that's cright!|"
              "I mean... I'll catch a lady's heart,|that's right!|Shining, sparkling,|gold and silver and jewels!",
    0x088F5E: "Pito talks like that,|but he's really a very delicate man.|"
              "The way his hands move so finely...|It's the magic of beauty...|"
              "And the serious look in his eyes|when he's making something...|Ahh, he's just wonderful!",
    0x088FC4: "My name is Rose...|You may not believe it, but long ago,|I was a fairly famous model.|"
              "Now I'm just an ordinary mother.|But now I have a big dream...|Would you do something for me?|",
    0x0891D8: "Isn't there a model somewhere?",
    0x0891E6: "A model is more than|just pretty looks...|What can I do|to make Melissa understand that?|",
    0x08921C: "That's it...|You're simply glowing now...|Please show it to Melissa...|",
    0x089243: "{05E806}, you say...|People often think that's what it takes, but...|"
              "that alone won't make you|a first class model...|",
    0x0892C0: "Oh?|What about the {05C048}?|",
    0x0892D1: "I see...|So my daughter has understood at last.|It's something like a light|that draws people to you...|"
              "Your charm as a person.|That's what it takes.|Thank you.|This is for you.|",
    0x08932D: "You received {05C071}.|You received {05C049}.|",
    0x089348: "Request No.18 solved!",
    0x089373: "And with this, my dream|of my daughter becoming|the best model in the world...|"
              "...is what I'd like to say, but...|...I never cared...|"
              "about my daughter's own dream...|What does Melissa want to be...?|What does she want to do...?|"
              "I should have thought of that...|Mothers always end up...|"
              "thinking of their children|as something that belongs to them.|'After all, I gave birth to them.'",
    0x089450: "...I never cared...|about my daughter's own dream...|What does Melissa want to be...?|"
              "What does she want to do...?|I should have thought of that...|Mothers always end up...|"
              "thinking of their children|as something that belongs to them.|'After all, I gave birth to them.'",
    0x0895AB: "{05E806}?|What does that have to do with models?",
    0x0895C0: "You're not a model, are you?",
    0x089619: "Up to now, I...|I thought I only had to do|what Mama told me...|"
              "To be a model like Mama.|I thought that was my dream...|But is it, I wonder...?|"
              "What do I... really...|want to do...?|",
    0x089691: "...Um... You see... (mumble mumble)|Uhhh... What should I do...|"
              "There's something... I want to ask...|of someone... (inaudible)|But even if I... told you two...|"
              "(inaudible)|You see...|It's about Momo...|",
    0x089707: "Does the name 'Momo' ring a bell?",
    0x08971F: "Do you really get it?|When I say Momo, I mean 'you know who'.|Wonder Momo...|Have you heard of her...?|",
    0x089754: "Does the name 'Wonder Momo' ring a bell?",
    0x08976B: "Heh heh heh heh...|(What a creepy laugh.)|",
    0x089786: "(From here on, the way he talks|suddenly changes.)|",
    0x0897A2: "Why, you are quite the 'you know what', too.|You truly understand these things.|"
              "You are what one might call|a 'kindred spirit'...|To know of Momo,|you must be quite the 'you know what'...|"
              "Well, between kindred spirits,|there is no need for words...|"
              "So, if you please,|bring me 'Momo'.|I hear it is quite a rare item, though...|",
    0x089844: "{04DA} thought about it for a moment...|"
              "'Spin, spin, spin' must be 'you know what',|she thought.|",
    0x089874: "{04DA} thought about it for a moment...|But she has no idea|what 'spin, spin, spin' could be.",
    0x0898A2: "Heh heh heh heh...|You have the {05C054}, I see.|Mmm, that sets my heart on fire...|"
              "It's what one might call|Mo Mo Mo Moe!|I would so love to see you|with it on...|"
              "...Now that we've come this far...|you do know what I am hoping for...|don't you?|"
              "(In a strangely high voice)|Come now, spin, spin, spin... Yes?|(In a disgusting tone)",
    0x089951: "Heh heh heh heh...|Oh, that is the {05C053}.|Momo... Mmm, that sets my heart on fire...|"
              "But what I truly want to see|is the {05C054}.|Well, between kindred spirits,|there is no need for words...|"
              "So, if you please,|bring me the {05C054}.",
    0x0899D1: "Momo... Momo...|Is she not here yet?|Heh heh heh heh...|(What a creepy laugh.)",
    0x089A04: "Oh, you are wearing the {05C055}?|...That is what one might call|an 'ultra rare item'...|Heh heh heh heh...",
    0x089A3C: "Momo... Momo...|Me so happy...",
    0x089A57: "...Um... You see... (mumble mumble)|Uhhh... What should I do...|"
              "There's something... I want to ask...|of someone... (inaudible)|"
              "But even if I... told you two...|(inaudible)|",
    0x089AC2: "...Uhhh...|Oh, never mind...|You two... wouldn't know,|would you? (Know what?)|"
              "...So... never mind... (mumble mumble)|",
    0x089B0E: "Request No.20: Did not appear!|",
    0x089B24: "I knew it...|If you don't know about it,|there's no point in telling you... (mumble mumble)|",
    0x089B62: "Heh heh heh heh...|Oh, that is the costume of Wonder Momo.|"
              "Mmm, that sets my heart on fire...|It's what one might call|Mo Mo Mo Moe!|"
              "...Now that we've come this far...|you do know what I am hoping for...|don't you?|"
              "(In a strangely high voice)|Come nooow, spin, spin, spin... Yes?|(In a disgusting tone)|",
    0x089BF7: "Wonder Typhoon!|", 0x089C04: "Spin! Spin!|More! More!|",
    0x089C1B: "What dynamism!|And what a glimpse! ...Ooooh!|It's the best! The very best!|"
              "It's what one might call|Mo Mo Mo Moe!|",
    0x089C58: "Request No.20 solved???",
    0x089C6D: "Reward: 0 Gald.|It's what one... might call...|Well, how should I put it...|",
    0x089C9E: "Heh heh heh heh...|You think of me as a stingy, odd man...|don't you?|Here... I will give you this...|",
    0x089CD8: "Well, between kindred spirits,|there is no need for words...|"
              "...This is what one might call|an 'ultra rare item'...|Heh heh heh heh...|",
    0x089D1F: "You received {05C055}.|",
    0x089D2D: "...My mom raised me all by herself.|She worked and worked|to make this shop what it is...|"
              "But lately, a nasty man|has been after it!|For my mom's sake, too,|I'm going to protect this shop.|"
              "Hey, you two...|Won't you help me?|",
    0x089DC6: "The nasty man is in this town right now,|having a look around.|"
              "He's a snooty man|who always says 'zamasu'.|",
    0x089DF8: "The nasty man is in this town right now,|having a look around.|"
              "He's a snooty man|who always says 'zamasu'.|I'll never let a guy like that|have our shop!",
    0x089E89: "...Because I... Because I...|got sick...|Mom had to borrow money|from a guy like that?|"
              "But we paid him back what we borrowed,|and the interest, too...|"
              "And still he wants|more and more money from us...|"
              "And on top of that, {04C007}...|changed the loan paper all by himself.|How can he get away with that?",
    0x089F2E: "The loan papers were switched...|And I'm sure|it was {04C007} who did it.|"
              "But... how did {04C007} manage|to switch them?|",
    0x089F7B: "I get it! That {04C007}...|He used a thief...|to switch the loan papers!|"
              "But how can we...|switch his paper|back to the real one...?",
    0x089FDA: "How can we...|switch his paper|back to the real one...?",
    0x08A003: "Welcome!|For you two, it's all half price!|...is what I'd like to say,|but this is a business, so...|"
              "How about a smile from me instead?|Smile! Smile!",
    0x08A052: "Ho ho ho...|Very soon, that shop will be mine, zamasu.|",
    0x08A105: "...Do you have|something to complain about, zamasu?",
    0x08A119: "1: You lent her money?{01}2: What's a loan paper?",
    0x08A136: "I lent money to the woman|at the item shop, zamasu.|She said she needed money|"
              "to cure her sick son, zamasu.|She asked me for it,|so I lent her the money, zamasu.|"
              "I have done nothing wrong, zamasu.|",
    0x08A19A: "It's a paper that you make|when you borrow or lend|things or money, zamasu.|"
              "Who borrowed what,|from whom, and when...|By when it has to be given back,|and on what terms...|"
              "You write all of that down, zamasu.|",
    0x08A201: "1: Ask about interest{01}2: What's a late fee?",
    0x08A221: "The one who borrows money|has to pay the lender back...|That much is only natural, zamasu.|"
              "But the borrower also...|adds some money|to say 'thank you for the loan', zamasu.|"
              "That is the interest, zamasu.|The interest can be zero, zamasu,|but that is very rare, zamasu.|"
              "How much it is...|is decided by the two of them|when they talk it over, zamasu.|",
    0x08A2E0: "If you're late in paying back,|it troubles the lender, doesn't it?|"
              "In other words, it's money|to say 'I'm sorry I'm late', zamasu.|"
              "The borrower pays it|when the money comes back late, zamasu.|",
    0x08A340: "1: Ask about collateral{01}2: Where is the paper?",
    0x08A35D: "Nobody lends money to a stranger|just like that, zamasu.|"
              "You can never be sure|that they will pay it back, zamasu.|"
              "So they have to offer|something as a guarantee, zamasu.|"
              "That is the collateral. It's mostly land|or a building, zamasu.|"
              "For the item shop,|the shop itself is the collateral, zamasu.|"
              "If they can't pay,|the lender gets the collateral, zamasu.|",
    0x08A403: "I have a loan paper as well, zamasu.|It says the same on the borrower's copy|"
              "and on the lender's copy, zamasu.|As long as I have that paper,|nobody can complain, zamasu.|"
              "It's a very precious paper, zamasu.|I keep it in a safe place, zamasu.|",
    0x08A478: "I've been so kind|as to explain it all, zamasu.|Did you understand, zamasu?|"
              "I should be charging you for it, zamasu.|",
    0x08A4AB: "{04D9} said this to {04C007}.|'Isn't that loan paper a fake?'|",
    0x08A4D8: "Ho ho ho...|What a very direct child you are, zamasu...|",
    0x08A4F3: "And where is your proof, zamasu?|As I told you before,|a loan paper...|"
              "says the same on the borrower's copy|and on the lender's copy, zamasu.|"
              "If I changed only my own,|there would be no point, zamasu.|"
              "What about the borrower's copy, zamasu?|You are not only not cute.|You are silly as well, zamasu.|"
              "It's rude to blurt out|any old nonsense you think of, zamasu.|",
    0x08A5AD: "Silly children who aren't even cute|should get out of here, zamasu!|",
    0x08A5CB: "A loan paper...|says the same on the borrower's copy|and on the lender's copy, zamasu.|"
              "If I changed only my own,|there would be no point, zamasu.|"
              "What about the borrower's copy, zamasu?|You are not only not cute.|You are silly as well, zamasu!",
    0x08A660: "I'm the owner of this house.|",
    0x08A674: "By the way...|That {04C007} did a terrible thing...|He ran off without paying his rent.|"
              "Couldn't you...|find him for me somehow...?|",
    0x08A6D1: "It seems... that man...|didn't only visit the item shop...|He went to the food shop as well.|"
              "I should never have rented a house|to a man like that...|",
    0x08A71D: "That {04C007}...|didn't even pay his rent...",
    0x08A735: "What! You found {04C007}?|......|I should come|and get the rent myself?|......|"
              "...Good heavens, what a man...|It has come to this, then...|I give up on that money.|"
              "I leave it to you two|to get what he owes me.|If you do get it, the money is yours.|"
              "Only...|when you've put that terrible man in his place...|please come and tell me about it.|"
              "I've had about enough...|I'm really angry with him...",
    0x08A81A: "Good heavens... I should never have|rented a house to a man like that...",
    0x08A838: "{04D9} told him about {04C007}.|",
    0x08A84F: "Is that so...!|He bowed and scraped|before a great merchant!|"
              "Well, well... Ha ha ha ha ha ha ha!|",
    0x08A88D: "......|......|Now I feel a lot better, too.|As I promised, the money is yours.|",
    0x08A8CC: "Request No.24 solved!", 0x08A8DF: "Reward: 3500 Gald.|...You already have it.|",
    0x08A902: "I haven't found anyone yet...",
    0x08A90F: "{04C007} left all of a sudden...|So I'm looking for|somebody new to rent the house to.|",
    0x08A943: "What a lovely house!|Maybe I'll just take this one?|...Hmm, but...|"
              "I wonder what my boyfriend will say...|What should I do...?",
    0x08A985: "Yoo hoo!|Over here! Over here!|",
    0x08A997: "I'm Calypso!|A dreamy girl who loves literature!|I just love|to read books in peace and quiet|under a poplar tree!|",
    0x08A9D2: "...What a liar...|", 0x08A9E0: "Oh, shut up!|",
    0x08A9EA: "Ahh... This is Ulysses.|We've known each other since we were small.|"
              "He's a weak, useless,|good for nothing boy.|So anyway... I, a girl of literature...|"
              "read a lovely story the other day...|It's all about|a girl who's graceful and pure...|Just like me...|",
    0x08AA81: "And then a prince|appears before the girl!|'It was written in the stars|that you and I should meet...'|",
    0x08AABE: "Ahh, how dreamy...|Yes, someday... someday...|I'll meet a prince,|"
              "just for me, and only for me!|",
    0x08AAF5: "Calypso...|You sound a bit... no, really...|...You sound really stupid.|",
    0x08AB1B: "Aaargh!!!!|Will you just shut up!|",
    0x08AB30: "You! Keep your mouth shut!|You good for nothing!|Or I'll kick you!|",
    0x08AB56: "......|Ummm, well...|I didn't mean it like that...|...Maybe I'll give you|just a little kick...|",
    0x08AB8D: "...My prince!|",
    0x08AB98: "It's you... I'm sure of it...|You're my prince!|You are, aren't you?|I mean, thou art, art thou not!|"
              "That settles it!|My very own... prince!|",
    0x08ABEF: "Ahh, my prince!|I'm the woman for you! I'm Calypso!|Dreaming, dreaming...|"
              "I'm at that dreamy age!|Put on a costume that's fit for a prince,|and whisper to me!|"
              "'It was written in the stars|that you and I should meet...'|"
              "And then... and then...|Ahh, be still, my heart!|",
    0x08AC86: "Ahh, my prince!|I'm the woman for you! I'm Calypso!|Dreaming, dreaming...|I'm at that dreamy age!|"
              "Now, my prince...|Whisper to me!|'It was written in the stars|that you and I should meet...'|",
    0x08ACFD: "Um... Calypso...|That's not a prince...|It's somebody dressed up|as a prince...|",
    0x08AD35: "Oh, will you just shut up!|You good for nothing!|I've made up my mind!|"
              "This one is my...|my very own prince!|",
    0x08AD74: "That's it... Yes!|Even when he's not dressed as a prince...|he's still my prince!|"
              "Now, my prince...|Show me who you really are!|",
    0x08ADCC: "Ohh, how wonderful!|I knew it.|You really are my prince...|",
    0x08ADEE: "......|...Calypso...|Why can't it be me!|Can't I be your prince, Calypso?|Then... in that case...|"
              "I'll show you that I'm brave, too...|that I can do it if I try!|"
              "Dungeons, monsters, bring them on!|",
    0x08AE7F: "Ulysses...|What... did you just say...?|",
    0x08AE99: "I'm sure... even when he's not|dressed as a prince...|he's still my prince!|"
              "Now, my prince...|Show me who you really are!|",
    0x08AEE9: "That Ulysses...|Where has he gone off to...?|He's so weak,|and he's good for nothing...",
    0x08AF1F: "I knew it.|You really are... good for nothing...|Why did you do a thing like that?|"
              "Is it all because of me?|......|Ulysses...|Now I finally know...|You are my prince...|",
    0x08AF7A: "I will be the prince!|",
    0x08AF94: "So, well, I'm sorry|for all the trouble!|This is to make up for it.|Please take it!|",
    0x08AFC4: "You received {05C005}.|You received {05C006}.|You received {05C007}.|",
    0x08AFEC: "Request No.23 solved!", 0x08AFFF: "Reward: 1500 Gald.|",
    0x08B017: "I've made up my mind!|I'm going to be a prince myself.|Dreaming, dreaming...|I'm at that dreamy age!|",
    0x08B054: "Calypso never, ever reads books.|But she fell completely in love|with that one...|"
              "Now it's 'prince' this|and 'prince' that, all day long.|You know, that book...|"
              "is a story for much smaller children...",
    0x08B0D8: "I'm sorry...|for all the trouble I caused...",
    0x08B0ED: "There was a note from Ulysses inside.|'I'm going on an adventure.|Please don't look for me.'|"
              "'......|Well, you can, if you want...'|"
              "'...I'm thinking of going...|to the Spirit Forest...'|",
    0x08B159: "I'm... a bird...|a bird... that can't fly...|Nobody...|listens to my song anymore...",
    0x08B193: "I'm... a bird...|a bird... that can't fly...|Nobody...|listens to my song anymore...|",
    0x08B1D7: "......|...What is it...?|",
    0x08B213: "From now on, I'll train many singers...|And one day...|they'll be better than I ever was.|......|"
              "You know, it gives me something to live for.|"
              "Until the very moment we die,|we never stop looking for it...|"
              "Something to live for...|A meaning to our lives...",
    0x08B29A: "I'm Treplev.|My mother... is the singer Arkadina...|"
              "There was a time when everybody|sang her praises.|But my mother...|"
              "Her throat and her body|are not what they used to be.|"
              "To sing, you need a trained throat|and strong stomach muscles.|"
              "Mother can't sing|the way she used to...|So she's lost all heart...|"
              "She just can't forget|who she used to be.|"
              "Isn't there anything I can do|to cheer her up...?|",
    0x08B3A8: "Mother can't sing|the way she used to...|So she's lost all heart...|"
              "She just can't forget|who she used to be.|"
              "Isn't there anything I can do|to cheer her up...?|",
    0x08B425: "...What can I do|to bring back Mother's spirit...?|",
    0x08B467: "...What can I do|to bring back Mother's spirit...?|What!|You two have an idea?|",
    0x08B49D: "Mother is full of energy.|She says that from now on,|she'll teach younger singers...",
    0x08B4CA: "Everyone grows old someday...|It can't be helped.|We just have to accept it.|......|......|"
              "Mother's past was wonderful, I'm sure...|But you mustn't cling to glory|that is long gone!|......|"
              "Because of who she used to be...|the mother I have now|is as good as dead!|"
              "...What can I do|to bring back Mother's spirit...?|",
    0x08B59C: "Arkadina,|you'll be on stage|for the first time soon!|",
    0x08B5B9: "Ohh, I'm so nervous...|Will anyone come to hear me?|",
    0x08B5DC: "You'll be fine! Just fine!|I'll bring all of my friends along!|"
              "After all, I'm your very first fan!|",
    0x08B61D: "Hee hee... Thank you!|But really... it's like a dream!|Me... a singer...|",
    0x08B651: "It's because you're so talented, Arkadina.|",
    0x08B670: "It's not only that...|I've been lucky, too.|But most of all...|I kept on going...|"
              "I never stopped singing...|I just kept on going...|",
    0x08B6C3: "I... love to sing.|If I couldn't sing anymore...|I'd...|......|......|"
              "No, even then...|I'd want to stay close to music.|I could write songs...|"
              "Or teach children how to sing...|"
              "There are so many ways|to be friends with a song!|After all, songs are...|what I live for!|",
    0x08B763: "Was that... Arkadina's past?|",
    0x08B77E: "If only you could show this to Arkadina...|"
              "If only she could see|who she used to be...|",
    0x08B7B5: "(How to show Arkadina|who she used to be)|{04D9} and {04DA}|will have to work together for this.|"
              "First, {04DA}...|will become the voice|that Arkadina used to have.|",
    0x08B862: "That's right! {04DA}|becomes a Diva.|",
    0x08B87E: "(How to show Arkadina|who she used to be)|{04D9} and {04DA}|will have to work together for this.|"
              "{04DA} changes into the Diva costume...|and becomes the voice|that Arkadina used to have.|",
    0x08B8ED: "And {04D9}...|will show Arkadina|a vision of the past.|",
    0x08BA48: "{04DA} is not good enough as a Diva yet.",
    0x08BA5F: "{04D9} cannot use the skill that is needed.",
    0x08BA74: "Everything is ready.|Let's show Arkadina|the stage of her memories.|",
    0x08BAA2: "There are so many ways|to be friends with a song.|After all, songs are...|what I live for...|",
    0x08BADB: "Mother!|",
    0x08BAE2: "Thank you... both of you.|You know, I feel much better now.|......|...That's right.|"
              "There are so many ways|to be friends with a song.|"
              "From now on, I'll train many singers...|And one day...|they'll be better than I ever was.|......|"
              "You know, it gives me something to live for.|"
              "Until the very moment we die,|we never stop looking for it...|"
              "Something to live for...|A meaning to our lives...|This is to thank you.|Please take it...|",
    0x08BBCB: "You received {05C048}.|You received {05C049}.|You received {05C04D}.|",
    0x08BBF3: "Request No.27 solved!", 0x08BC06: "Reward: 5000 Gald.|",
    # lines of banks 1D-22 that were whole but stiff
    0x074C51: "As long as you're alive,|good things are sure to come around...|Of course, there are hard times, too...|"
              "But that's how we all live our lives...",
    0x074E1C: "......|......|Mom...|",
    0x08014A: "Welcome! This is Tortis!|...Well, I say that, but...|I've only just moved here myself,|so I don't know much about it.|",
    0x0805EB: "...You couldn't catch him?|...I thought as much...|He's so awfully quick...",
    0x08454E: "Fishing is dynamic! Fishing is active!|You could call it|a battle with the fish!|"
              "The careful planning|when you set up your tackle!|The clever strategy!|"
              "You don't just sit around and wait|until something bites!|"
              "You sharpen your senses to the limit,|and you concentrate!|"
              "And when you get a bite, it's a contest|of strength and stamina with the fish!|"
              "You guide the fish with skill,|so that it can't break your line...|"
              "And in the one moment that it flinches...|you haul it up! Got you!!!|"
              "Nothing in the world can match|that one moment!|"
              "Ahh... Fishing is such a fierce...|and passionate battle!|......|That's what I think about it.|"
              "Did that give you a small glimpse|of my love for fishing?|",
    0x08482A: "It's a shame|that you beat me to it, but...|I have more fishing friends now,|so I'm perfectly happy.",
    0x088316: "...Welcome.|What? You're not here to shop?|......|......|"
              "...You see, when my son was sick|some time ago...|I borrowed money|from a certain man...|"
              "That man was {04C007}...|I'm sure that I paid it all back|after that, but...|"
              "he demanded|an outrageous amount of interest.|It was twice|the money I had borrowed.|"
              "The loan paper had all kinds of terms...|that had been added afterwards...|......|"
              "But... but still...|I worked as hard as I could,|and I paid the interest.|"
              "And then {04C007} said this to me.|'You were late with the interest.|So now...|"
              "you have to pay a late fee!'|And that was ten times|the money I had borrowed...|"
              "...I can't possibly pay|that much money now.|......|I was tricked.|"
              "{04C007} was after my shop|from the very beginning.|...What am I going to do...|"
              "When I think about the money,|I feel like I'm losing my mind...",
    0x0885A6: "I see... So that's|what {04C007} said...|I told you this before, but...|"
              "the loan paper had all kinds of terms...|that had been added afterwards...|"
              "My own copy had been switched, too.|It's true that I can't say for sure|that {04C007} did it.|"
              "...I don't have any proof, either.|But... but still...|",
    0x0887AD: "Ho ho ho... Very soon,|that shop will be mine, zamasu.|It can't be helped, zamasu...|"
              "If somebody can't pay back|the money they borrowed...|I get the shop as collateral.|"
              "That was the deal, zamasu.|",
    0x0888F2: "At long last,|this shop is mine, zamasu.|",
    0x088CF3: "Ahh, I'm such a happy man.|Just being with you|puts my heart at ease.|"
              "Words like 'man and woman'|just aren't enough for it.|"
              "You could say...|you're the other half of my soul!|Ha ha ha!",
    0x088D5C: "He's a good man,|and he has money, too, but...|for some reason, my parents|are dead against the marriage.|"
              "But I... I'm going to marry him.|Happiness is something|that's inside your own heart...",
    0x088E0A: "Bang, bang, bang...|I'm a craftsman!|...Hm? Is there something you want?|",
    0x089041: "Parents pass their dreams on|to their children...|Sometimes it's a dream|"
              "that they could never fulfill...|And sometimes they dream|that the child will go beyond them,|"
              "and climb even higher.|I want my daughter to be|the best model in the world...|"
              "That... is what I wish for.|But she has the wrong idea|of what a model is.|"
              "It would be easy|for me to tell her the answer...|But with nothing but my words...|"
              "I don't think she'd truly understand.|That's why I have to show her|a real, working model...|",
    0x089147: "Oh? Young lady...|Could it be... that you've|worked as a model before?|Won't you help me?|"
              "I want Melissa to understand|what a model truly is...|But for that,|your personality is important.|"
              "And that is also the answer|that I want to give her.|",
    0x089284: "To show what a model truly is,|your personality is important.|"
              "And that is also the answer|that I want to give her.|",
    0x0894ED: "To be a model, you just need|a nice figure and a pretty face, right?|"
              "Somehow, I just don't get|what Mama is saying...",
    0x089523: "{05E806}...|I think I get it now.|A model...|isn't only about pretty looks.|"
              "It's something|that shines out from inside...|What matters|is your charm as a person...|",
    0x08957E: "{05E806}?|I knew it...|To be a model, you just need|a nice figure and a pretty face!",
    0x089E41: "I see. So his name is {04C007}...|I'll never let a guy like that|have our shop!|"
              "Ask my mom about the debt.",
    0x08A071: "It can't be helped, zamasu...|If somebody can't pay back|the money they borrowed...|"
              "I get the shop as collateral.|That was the deal, zamasu.|"
              "I'm... not a bad person, zamasu.|I only follow the rules as rules, zamasu.|"
              "And I do have the loan paper, zamasu.|",
    0x08B819: "It seems that's the wrong costume.|Its name may well have|fewer than seven letters.|"
              "Spell it just as it is written|when you change clothes.",
    0x08B95D: "That's right! The one {04D9} wears|is the Juggler costume.|",
    0x08B979: "{04DA} is the voice...|and {04D9} is the vision.|Each of you has a part to play.|"
              "But remember that Arkadina|is an amazing singer.|Just putting on the Diva costume|won't be enough.|"
              "And as for {04D9}...|just putting on the Juggler costume|isn't enough, either.|Think about what is needed.|",
    0x08BA1C: "{04DA} is not wearing the Diva costume.",
    0x08BA32: "{04D9} is not wearing the Juggler costume.",
    # bank 23: Euclid Village
    0x08E86B: "This is Euclid Village.|One of the Time Warriors,|the scholar Klarth, lives here.|"
              "One year has passed|since Klarth came back here.",
    0x08E8B1: "{03D9}Euclid Village", 0x08E8BB: "{03D9}Item Shop{01}'Bishop'", 0x08E8CA: "{03D9}Food Shop{01}'Vegit'",
    0x08E8D9: "{03D9}House of Silver,{01}'Treasure Hunter Z'", 0x08E8F2: "{03D9}Puck's House",
    0x08E919: "It's a well.|Don't waste any water.", 0x08E933: "It's delicious!",
    0x08E9C8: "This is Euclid Village.|It's a nice, peaceful place.",
    0x08E9E3: "You know, somewhere...|there's a great big tree|that makes something called mana.|"
              "It's very important|for the whole world...|So we have to protect it.",
    0x08EA33: "...I don't know anything|about difficult studies, but...|that thing called magitech...|"
              "was used as a tool of war, wasn't it?|Maybe it was a good thing|that Dhaos smashed it to pieces.|"
              "In a war...|both sides are in the wrong.",
    0x08EAA7: "I'm so glad that the war is over.|I hear there was a terrible battle|on the Valhalla Plains.|"
              "They say that place|still hasn't fully recovered.",
    0x08EAFB: "This is Mr. Klarth's school.|...If I had to choose...|"
              "I like Miss Miraldo's lessons better.|...I mean, they're easier to understand.",
    0x08EB4D: "Big or small, there's always|a war going on somewhere.|"
              "But when Dhaos attacked,|all the other wars came to an end.|"
              "People had to stop fighting|and stand together.|The best way to end a war...|"
              "is an even bigger war.|How ironic...",
    0x08EC8E: "{03D9}...What kind of costume|would you like?|",
    0x08ECAB: "A weird guy took my treasure!|He ran into the Earth Cave with it!|Please get it back for me...|",
    0x08ECF7: "This is what he looks like!|", 0x08ED06: "He should be in the Earth Cave.|",
    0x08ED2A: "Please get my treasure back.|", 0x08ED3E: "You gave Puck the oak box.|",
    0x08ED56: "Oh, this is it! This is it...!|My treasure box!|",
    0x08ED6F: "Let's see...|My big leaf, and my horseshoe...|My bagworm's coat,|and my snake skin...|"
              "My big pine cone,|and my acorn necklace...|The wooden doll|that Papa carved for me...|...It's all here!|",
    0x08EDE9: "Thank you for getting it back!|I'll give you|my best treasure for it.|It's a stone that sparkles!|",
    0x08EE24: "You received a crystal.",
    0x08EE35: "And this is from Mama,|to say thank you!|", 0x08EE4B: "You received {05C01E}.|",
    0x08EE59: "Request No.12 solved!", 0x08EE6C: "Reward: 400 Gald.|",
    0x08EE83: "Thank you for getting|my treasure box back.",
    0x08EE9B: "This is the box with my treasures.|You can look inside,|but please be careful with it.",
    0x08EEC9: "It's full of all sorts of junk...|Oh...? There is a clear stone|that sparkles.|Could this be... a crystal?|",
    0x08EF12: "It's full of all sorts of junk...|",
    0x08EF2A: "Our Puck is a lively boy|who loves to play in the mountains.|"
              "But sometimes he picks up strange things|and brings them home...|That does worry me a little.",
    0x08EF78: "...Hey, young lady.|",
    0x08EF87: "You've worked as a Geomancer before,|haven't you?|...Won't you listen to what I have to say?|",
    0x08EFC7: "Hmm... You see...|There was a stone tablet|that showed where to find the Ooparts.|"
              "I broke it into three pieces|and hid them somewhere in Valhalla...|"
              "But the lay of the land has changed...|Now I have no idea where they are...|"
              "Young lady, you can sense the flow|of the earth's energy...|and find hidden veins of water, can't you?|"
              "Would you use that power...|to find the pieces|of the stone tablet for me?|",
    0x08F088: "There's a way to find things|that are buried in the ground.|It's called 'dowsing'.|"
              "You use a metal rod or a pendulum...|to sharpen a person's sixth sense.|"
              "I want you to search for the pieces|by dowsing, young lady.|"
              "Don't you worry...|I'll make the dowsing tool for you.|"
              "First of all, I need|something to make it from.|Bring me a crystal ball.|",
    0x08F150: "Isn't there a Geomancer somewhere...?",
    0x08F169: "You've brought a crystal ball?|Just wait a moment...|"
              "A silver weight,|a cord of braided silk,|and the crystal ball.|......|......|"
              "...It's done.|Here, take it...|",
    0x08F1C5: "You got the dowsing pendulum.",
    0x08F1DA: "This pendulum will swing|when you get close|to the thing you're looking for.|"
              "But if you don't have|enough training, young lady...|you'll find it hard to understand|what the swinging means.|"
              "And above all...|don't forget to put on|the Geomancer costume!",
    0x08F253: "There's a way to find things|that are buried in the ground.|It's called 'dowsing'.|"
              "I'll make the dowsing tool for you.|I need a crystal ball|to make it from. Bring me one.|",
    0x08F2BA: "Have you found|the pieces of the tablet?|The dowsing pendulum will swing|"
              "when you get close|to the thing you're looking for.|"
              "But if you don't have|enough training, young lady...|you'll find it hard to understand|what the swinging means.|"
              "And above all...|don't forget to put on|the Geomancer costume!",
    0x08F349: "Oh, this really is it!|The treasure tablet!|...My... dream...|...Thank you.|"
              "Take this for your trouble.|",
    0x08F387: "You received {05C041}.|", 0x08F395: "Request No.16 solved!", 0x08F3A8: "Reward: 1000 Gald.|",
    0x08F3C0: "But... this is no more than a clue.|There's a treasure|sleeping somewhere in this world...|"
              "I want to find the lost Ooparts.|...With my own hands, if I could...|"
              "But I don't have|much time left...",
    0x08F439: "...Hey there, you who carry on my dream.|",
    0x08F450: "Did you find out what the writing|on the tablet means?", 0x08F46B: "Did you find the Ooparts?",
    0x08F5ED: "Request No.17 solved!", 0x08F600: "Reward: 6000 Gald.|",
    0x08F618: "I'll be a treasure hunter|until the day I die.|Now I'm thinking of looking|for another treasure.|"
              "My name is...|Treasure Hunter Z!",
    0x08F664: "Hunting for treasure...|That's my dream...|I'll be a treasure hunter|until the day I die.|"
              "My name is...|Treasure Hunter Z!",
    0x08F6AE: "Do you believe in dreams...?|My dream is a treasure|that sleeps somewhere in this world...|"
              "It's to find the lost Ooparts.|Ooparts are things that can't exist|in the time they come from.|"
              "They're far too complex,|and made of impossible materials.|To find those Ooparts|was my dream.|"
              "...It was, once.|......|I've grown too old...|If only there were someone...|to carry on my dream...|",
    0x08F788: "The tablet that shows|where the treasure is has come back...|"
              "But I don't have... the strength|to go and look for it anymore.|"
              "Still, I'd like to see an Oopart,|if only once.|...Won't you go and look for them|in my place?|",
    0x08F80A: "...Thank you.|First of all, we have to find out|what the writing on the tablet says.|"
              "If there were a real scholar,|he might be able to read it.|"
              "A scholar called Klarth|lives in this village...|Why don't you ask him about it?|",
    0x08F880: "My old man's name is Silver, you know...|He used to call himself|'Treasure Hunter Z' in the old days.|"
              "Why 'Z'? I have no idea...|He was so strong and handsome back then...|"
              "I wish he'd stop saying|that he's grown old...|and go on hunting for treasure|for as long as he lives...",
    0x08F923: "There was a girl named Nancy|in this shop, and everyone came to see her...|"
              "But she got married|and left the village...|Now her mother Maggie|is doing her best to run it.|"
              "But, you know... I...|only came to this shop|because of Nancy...",
    # bank 24: Valhalla Town, a hundred years later
    0x090001: "{03D9}Valhalla Town", 0x09000A: "{03D9}The Happy Couple's House",
    0x090017: "{03D9}House of Otto Gustav{01}von Trittenheim III", 0x090037: "{03D9}House of Fortunes",
    0x090043: "{03D9}House of Funk,{01}Master Songwriter (?)", 0x09005C: "{03D9}House of Hammer the Craftsman",
    0x09006C: "{03D9}Elizabeth's House",
    0x0901B9: "Hey, hey! Dear customers!|To thank you for always coming to us...|"
              "we now have costume grab bags!|They're 1000 Gald each,|and what's inside is a surprise!|"
              "No, no, we're not trying to get rid|of old stock or anything...|"
              "It's to thank you|for always coming to us!|The great costume grab bag sale|is on right now!|"
              "Boom, boom! Toot, toot!|...But some of them are duds.|Will you buy a grab bag?|It's 1000 Gald!",
    0x090298: "Oh, please buy one...|No, no, we're not trying to get rid|of old stock or anything...|",
    0x0902C8: "Will you buy a grab bag?|It's 1000 Gald!",
    0x090313: "You don't have enough Gald...", 0x090321: "Full of excitement,|you opened the bag...|",
    0x090339: "'You win! Have another one!'|It seems that you get|one more grab bag.|"
              "But when you think about it...|it's a dud, after all...|",
    0x090386: "'Lucky you! One more!'|That was all there was in this bag...|",
    0x0903B0: "'You win another bag!'|Wow... I'm so happy...|No, I'm not happy at all.|",
    0x0903E1: "'Go forward to the next bag.'|This isn't a board game...|But it seems that you get|one more grab bag.|",
    0x09041C: "'Once more!'|", 0x090426: "Will you pick another grab bag?",
    0x09043C: "'Good luck comes|to a house full of laughter!'|Argh! It was empty...|It's nothing! It's a dud!|",
    0x09046A: "'Someday, something good will happen!'|What's that supposed to mean!|It's nothing! It's a dud!|",
    0x090492: "'We're so sorry...'|That doesn't help me much...|It's nothing... It's a dud...|",
    0x0904BC: "'You may find a wonderful boyfriend!'|I didn't ask for my fortune!|It's nothing! It's a dud!|",
    0x0904E8: "'It's a dud!'|...I'm speechless.|It's nothing... It's a dud...|",
    0x09050E: "'This one is empty.'|That... That can't beeeeee!|It's nothing! It's a dud!|",
    0x09053C: "'Try again next time!'|Yes, yes, on to the next one.|It's nothing! It's a dud!|",
    0x090568: "'Please buy again!'|Grrrrr! I've been trickeeeeed!|It's nothing! It's a dud!|",
    0x090594: "'Nothin'.'|",
    0x09059C: "You stopped picking bags.|Somehow, you feel as if|you've lost out on something...",
    0x0905CA: "Ohhhhhhhhhhhhhhhh!|Ohhhhhhhhhhhhhhhh!|The grand priiiiiiize!!!|There was a Gal costume inside!|",
    0x090610: "This is a piece that people who like|that sort of thing can't resist!|"
              "Hang it up! Or put it on!|Do this with it! Or do that!|It's a rare item, so treasure it!|",
    0x09065D: "There was a {05E806} inside.|",
    0x0909B5: "......|My husband is... no doubt about it...|...cheating on me.|How do I know?|"
              "Well, it's what they call|a woman's intuition.|After all, I've been a woman|since the day I was born.",
    0x090A0B: "An old lady called Elizabeth|lives in this house.|The sweets that she makes|are the best there are!",
    0x090A48: "This is the house|of the happy couple.|Ahh, how nice...|"
              "Marriage is best...|while it's still fresh.|I'd love to go back, too...|to those days...",
    0x090A9B: "My granddaughter's birthday|is coming up soon...|But my legs are bad...|"
              "And above all, I'm scared of heights,|so those flying machines are no good for me.|"
              "That's why I can't go|and see my granddaughter.|"
              "I'd like to send her|a birthday present, at least...|"
              "Won't you two take it to her|in my place?|",
    0x090B49: "Thank you.|My granddaughter|lives in Olive Village.|Her name is Arisa...|",
    0x090B6E: "You took the present.|",
    0x090B7E: "My granddaughter|lives in Olive Village.|Her name is Arisa...|"
              "I wonder if she'll be happy|with a birthday present like that...",
    0x090BBB: "Oh, it's you two.|...What? A letter from my granddaughter?|Now, let me see...|"
              "'Grandma, thank you|for the birthday present...'|'But you know...'|"
              "'Arisa wasn't... all that happy.'|'Because for me...'|"
              "'being able to see you, Grandma,|is the best present of all.'|"
              "'So next time,|Arisa will come to see you...'|"
              "'and then I'd like you to teach me|how to make your sweets.'|"
              "'Would it be greedy|to get two presents?'|'...From Arisa.'|......|"
              "Arisa... I'm...|such a lucky woman...|...Thank you, both of you.|Please take this.|",
    0x090CF8: "You received {05C011}.|", 0x090D06: "Request No.1 solved!", 0x090D18: "Reward: 250 Gald.|",
    0x090D2F: "Now I'm going to try|to come up with some new sweets.",
    0x090D4F: "Making clothes for 400 years!|We're your very own 'Albatross'!",
    0x0911D9: "Request No.2 solved!", 0x0911EB: "Reward: 800 Gald.|",
    0x0911BF: "You received {05C06E}.|You received {05DA}.|",
    0x0916F0: "You'll do it for me!|",
    0x09185D: "You received {05C06D}.|You received {05C00B}.|You received {05C00D}.|",
    0x091885: "Request No.3 solved!", 0x091897: "Reward: 2000 Gald.|",
    0x091A80: "(Here is a hint)|{04D9} and {04DA}...|can travel through time and space.|"
              "So if you find that ancestor,|you can paint his portrait.|",
    0x091B7A: "Ask the wife|what her husband's name is?",
    0x091DC7: "...Hm?|HEY! GIRL!|",
    0x0920FF: "......{04C006}?|",
    0x09214A: "The song that {04DA} will sing|has been decided!",
    0x09215F: "Request No.8 solved!", 0x0921CA: "You received {05C028}.|",
    0x092422: "Lyrics:{01}Funk and {04D8}|", 0x092437: "Lyrics:{01}Funk and Dad|", 0x09244C: "Lyrics:{01}Funk and Papa|",
    0x09245E: "Lyrics:{01}Funk and Big Bro|", 0x092474: "Lyrics:{01}Funk and Old Man|", 0x092487: "Lyrics:{01}Funk and Mom|",
    0x09249C: "Lyrics:{01}Funk and Mama|", 0x0924AE: "Lyrics:{01}Funk and Big Sis|", 0x0924C4: "Lyrics:{01}Funk and Boss|",
    0x0924D7: "Lyrics:{01}Funk and Lord|", 0x0924F1: "Lyrics:{01}Funk and My Dear|", 0x09250C: "Lyrics:{01}Funk and Grand One|",
    0x092526: "Lyrics:{01}Funk and Great Leader|",
    0x092541: "Vocals:{01}{04DA}|", 0x09254C: "'{04C006} and You'|",
    0x09255A: "Here I am now...", 0x092566: "thinking back once more", 0x092572: "to times so far away,{01}to times just like a dream",
    0x092589: "Would you smile at me{01}and say it's all in my mind?", 0x0925A2: "One tiny little wish:",
    0x0925AD: "{04C006}, just you and me!", 0x0925BA: "We shall meet again, yes...{01}{04C006}!",
    0x0925D4: "The days when we were young", 0x0925DE: "live on forever{01}here in my memories",
    0x0925F3: "Ahh, {04C006}...{01}{04C006}, {04C006}!",
    0x092640: "You received {05C043}.|",
    0x0926F2: "Request No.9 solved!", 0x092704: "Reward: 850 Gald.|",
    0x09272E: "I'm a girl who dreams|of being a fashion designer!|I take a costume and a costume,|"
              "in other words, I remake them...|and turn them into another one!|"
              "Give me at least two costumes|that you've mastered!|",
    0x092795: "{03D9}Now, what kind of costume|shall I maaake?|",
    0x0929F9: "Request No.30 solved!", 0x092A0C: "Reward: 9850 Gald.|",
    0x092A24: "You got {05C03F} and {05C056}.",
    0x092B2B: "Would you care to hear|about the demon Druaga?",
    0x092D84: "Sooo, I like, wanna tell fortunes,|and that's why I came here to learn!|"
              "But Madam doesn't teach me|anything at aaall...|That's a problem, you know?|"
              "Won't somebody teach me|how to tell fortunes...?|"
              "Wanted: a wonderful fortune teacher!|Something like that?|",
    0x092E0C: "...Heyyy, you, the girl there.|What's your naaame?|",
    0x092E25: "{04DA}...?|Then you're my little {04DA}!|Tina has decided!|"
              "Hey, hey, little {04DA}...|You've got a talent|for telling fortunes, don't you?|"
              "Pleeease! Teach me! Teach me!|",
    0x092E86: "Hey, hey, little {04DA}...|You've got a talent|for telling fortunes, don't you?|"
              "Pleeease! Teach me! Teach me!|",
    0x092EC9: "Then it's fortune tiiime!|Uh huh, uh huh, so that's how you do it...|And what comes next?|I see.|"
              "The look in your eyes and the way|you move your hands matter, too!|"
              "You're a great teacher, little {04DA}!|Tina feels like...|she can do it all by herself now!|"
              "I'm, like, so grateful, you know?|Here's a present from Tina!|",
    0x092F63: "You received {05C06F}.|", 0x092F71: "Request No.10 solved!",
    0x092F84: "Reward: 666 Gald.|...What a nasty number...|Well, this is Tina, after all...|",
    0x092FB5: "Let's see, your lucky spot|for tomorrow is the sea.|Beware of accidents on the water!|...So there!|"
              "Your lucky color is shocking pink.|That's Tina's favorite color!|...So there!|"
              "As for your luck in love...|After 154 years or so...|"
              "you may just meet|a wonderful someone!",
    0x093040: "Then it's fortune tiiime!|Uh huh, uh huh, so that's how you do it...|Huh? And what comes next?|"
              "Whaaat...? Why does it do thaaat?|...I don't really get it!|Um... Could it be...|"
              "that my little {04DA}...|isn't a very good teacher?|...Just saying?",
    0x0930BF: "Then it's fortune tiiime!|...Huh?|You're not wearing the {05C04B}?|"
              "You know, for me,|looks come first, so...|that kinda bothers me|a little...",
    0x093111: "Whaaat! You lost|the {05C04B}?|I, like, totally|can't believe it, you know?",
    0x09313B: "Oh, my little {04DA}!|Tina is, like, a real fortune teller|now, you know?|"
              "But now I want a good tool for it...|You know, for me,|looks come first, so...|"
              "I want, want, want|a really good crystal ball!|",
    0x0931C0: "Yippee! Ultra lucky!|Thank you, little {04DA}!|"
              "Tina just knew|that you'd say that, {04DA}!|Then I'm, like,|counting on you, yodelay hee hooo!|",
    0x09321C: "Oh, my little {04DA}!|Where's the crystal ball?|My ball?|Wow, you brought it for me?|"
              "Hooray, it's a ball! A ball!|And now Tina|is a crystal ball fortune teller!|"
              "My little bally ball...|It's, like, just perfect, you know?|",
    0x093287: "Request No.13 solved!",
    0x09329A: "Reward: 666 Gald.|...What a nasty number...|Well, it's because of Tina...|",
    0x0932CC: "Oh, that's right!|To thank you...|I'll give this little ball here|to my little {04DA}!|"
              "It's a ball that I happened to find...|But it can't tell fortunes at aaall!|"
              "It's a very weird little ball!|",
    0x0933AE: "Oh, my little {04DA}!|Is my crystal ball still not here?",
    0x0933C4: "Tina is the wacky and playful|crystal ball fortune teller!|Let's see... I see it, I see it.|Your future...|"
              "...It will rain tomorrow!|Hmmm, I see it, I see it.|It's hazy, but I see it.|"
              "...I see Tina's face,|all bent out of shape!|Yes, yes, I see it, I see it.|"
              "You're sure to find|what you're looking for.|In about 154 years!|"
              "I don't really get it! Tee hee!|",
    0x09347D: "Yippee! Ultra lucky!|Thank you, little {04DA}!|Then teach me! Teach me!|"
              "...Oh, that's right!|I'd better get ready, too.|"
              "What kind of fortunes|shall I teeell...?|Fortunes from boobs!|...Or something? Yippee!|",
    0x0934FD: "Honestly...|I guess I'll just have to do|everything myself.|If only there were|a Smith somewhere...|",
    0x093539: "...Listen, kid...|I think you've got talent,|so I have something to ask of you.|"
              "I'm a craftsman,|and I want you to help me with my work.|",
    0x09358D: "Kid... What's your name?|{04D9}, huh?|Listen to me, {04D9}...|"
              "I polish metal,|and I make ornaments out of it.|"
              "Up to now, I've worked together|with an old man called Smith...|"
              "But he hurt his back...|and he can't work for a while.|"
              "So I want you to be the Smith|in his place, {04D9}.|"
              "But I can't do sloppy work...|so be ready for it.|",
    0x093666: "Good! That's all the work|for the time being.|But, {04D9}...|could you help me|with one more thing?|",
    0x093699: "What I've just made...|as an extra...|has nothing to do|with my work.|",
    0x0936C8: "{04D9}, I want you to give this...|to a certain woman.|Her name is Sabrina.|"
              "By now, Sabrina should be|at the top of the tower.|It's the tower|with a heart on its roof...|",
    0x09372A: "Hmm, it's not quite there.|Maybe you haven't trained enough|as a Smith.",
    0x093751: "{04D9}...|I don't think you can be a Smith|in those clothes.",
    0x093770: "Hey, {04D9}...|What happened to the {05C02F}?",
    0x093788: "What did Sabrina say?|By now, Sabrina should be|at the top of the tower.|"
              "It's the tower|with a heart on its roof...|",
    0x0937C8: "Hey there, {04D9}!|...Thanks.|I've put you to a lot of trouble.|...In all sorts of ways...|",
    0x0937F3: "You received {05C06D}.|You received {05C01F}.|", 0x09380E: "Request No.11 solved!",
    0x093839: "...Well, you know...|I'm no match for Sabrina.|...In all sorts of ways.",
    0x093865: "...Well, you know...|I'm no match for Sabrina.|...In all sorts of ways.|",
    0x093892: "{03D9}Ask about crystal balls?",
    0x0938AC: "Well... I mostly work with metal...|I'm sorry,|but that's not really my field...|"
              "Hmm, come to think of it...|I hear that an ancestor of mine,|a man named Pito, was good at it...|"
              "But, well...|he's been dead for a long time now...",
    0x093926: "...Are you ready?|Then let's get to it, {04D9}!|",
    0x093960: "We can't make|crystal balls here...|...But an ancestor|of Master Hammer...|"
              "is said to have been good|at that kind of work...",
    0x0939AF: "My master comes from|a long line of craftsmen.|He's very strict|when it comes to making things.",
    0x0939EA: "That Tina who's living here...|I wish she'd just go away.|"
              "I don't know why, but just talking to her|makes me angry...",
    0x093A29: "I'm working on new ways|to tell fortunes.|Like looking at the bite marks|"
              "in an apple. 'Bite Fortunes'!|Or blowing a trumpet while I do it.|'Trumpet Fortunes'!|"
              "...What? Those already exist?",
    0x093A8B: "Oh, that Hammer!|He's so good with his hands, but...|as a man, he's really clumsy!",
    0x093AB8: "Grab bags, my foot!|There's nothing in them|but Trainee costumes!|"
              "It's a swindle! A swindly dwindly,|dwindly swindly swindle!|"
              "Is there really a bag|with a Gal costume in it?|All of my pocket money|will be gone soon...|"
              "Heh heh, heh heh...|Next time, it'll be a Gal! A Gal!|",
    # bank 26: the staff's room in the box
    0x098001: "{03D9}In this box:{01}'The Bonus Room'", 0x098012: "{03D9}In this box:{01}'The Music Room'",
    0x098023: "{03D9}In this box:{01}'The ??? Room'", 0x098034: "{03D9}In this box:{01}'Lilith's Room'",
    0x098045: "{03D9}In this box:{01}'Nobody's Room'",
    0x098058: "{03D9}'The Shop That Seems Secret{01}but Isn't'",
    0x098458: "I'm Old Man G, and I love cats.|Hmmm... Kitty, kitty!|I wrote the scenario.|I'm Shinmen G no Shin.|",
    0x09848D: "{03D9}1: Tell us about the scenario!{01}2: Give us hints on requests!",
    0x0984AF: "{03D9}1: Tell us about the scenario!{01}2: About the requests",
    0x0984CD: "The real hero of this story...|is, in fact, Dhaos.|"
              "I had to write a scenario|that leads up to Phantasia...|"
              "and I wanted to give Dhaos|an even deeper background.|That is the part of the scenario|"
              "that begins with|the space time of darkness.|...By the way...|"
              "Phantasia has its drama CDs|and its novels...|"
              "And on top of that, each of you players|has your own feelings about it.|"
              "I think that all of those|are 'another story'.|"
              "The Cless and friends and the Dhaos|of this Narikiri Dungeon, too...|"
              "are 'one more world',|'one of the possibilities'.|Please think of them that way.|"
              "The 'true history'|is in the heart of each of you.|......|......|"
              "On the other hand, there was the original part|that I could write as I liked...|"
              "The episodes of Dio and Mel,|for example...|or the lines of the townspeople.|"
              "I had quite a lot of fun with those.|And as for the side quests,|the requests, that is...|"
              "I made up|all kinds of different stories...|So please, do complete them all.|",
    0x0986B5: "Now then, about Request No.28...|......|...Let's see...|There is someone in this box...|"
              "who has something to do|with Request No.28.|That's all you get for a hint...|",
    0x09871A: "You know all about Request No.28 now.|"
              "Thunder Sword|and the Battle Maiden's Raijinken...|"
              "are both devastating skills|of the thunder element!|"
              "If it were that 'old man'...|he might just be able|to do something about them?|",
    0x098787: "Would you like to go over|the hints for the requests?",
    0x09879D: "Oh, so you beat Lilith.|She may well turn up|in some other game again...|",
    0x0987E2: "For Request No.3,|you need to find out a name.|Ask the wife of the happy couple|for the name.|"
              "For Request No.8, keep on picking up|the trash, over and over...|"
              "and talk to Funk. Then the song|will be finished.|"
              "For Request No.9, once the circus|comes to Olive Village...|I think the rest is easy.|"
              "Request No.14 appears when the woman|who feels sorry for Lucy|has turned up in the village.|"
              "To get a crystal ball...|you first have to solve Request No.12...|and be given a crystal.|"
              "Have you been to Puck's house|in Euclid Village?|Once you have a crystal ball...|"
              "you can go on to solve|Requests No.13 and 16.|"
              "By the way, the craftsman|who can make a crystal ball...|"
              "is in Valhalla Town,|in the space time of Suzu.|"
              "For Request No.15,|your personality is important.|"
              "To draw a funny manga,|you need a funny personality.|In other words, be Funny,|or be a Klutz!|"
              "And for a work that gives people dreams...|have you guessed it?|"
              "In other words, a girl|who is a Dreamer or a Gal!|"
              "...But getting just the personality|that you want...|may be quite hard to do.|"
              "Request No.20 does not appear|at first, but...|now that you have come this far...|"
              "I'm sure that the odd man|will have something to ask of you.|"
              "For Request No.21, you need to listen|to the wife and the husband in turn...|"
              "and more than once, too.|Requests No.22, 24 and 26|belong together.|"
              "They are the first, second and last part|of 'The Wicked Merchant'.|"
              "So as long as you haven't found|and solved Request No.22,|the one about saving the shop...|"
              "Requests No.24 and 26|will not appear.|",
    0x098B41: "You know the weird parody songs|in this game, oink?|"
              "You can listen|to the original versions here, oink.|"
              "By the way, you can't stop a song|once it has started, oink.|",
    0x098B99: "{03D9}1: 'Promise and You'{01}2: 'Bunny Hunter Dio'",
    0x098BBB: "{03D9}The original song is...|BE ABSENTMINDED.|He wrote the lovely music:{01}Shinji Tamura|"
              "He put lame words to it:{01}Shinmen G no Shin|",
    0x098C6C: "Our promise, just you and me!", 0x098C7A: "We shall meet again, yes...{01}it's a promise!",
    0x098CB4: "Ahh, if only we could...{01}meet each other once again!",
    0x098CCC: "{03D9}The original song is...|FIGHTING OF{01}THE SPIRIT.|He wrote the cool music:{01}Shinji Tamura|"
              "He put silly words to it:{01}Shinmen G no Shin|",
    0x098D35: "In search of fairy tales!", 0x098D45: "He runs across the land!", 0x098D55: "Who? Who is that man?",
    0x098D63: "Oh, yeaaah!", 0x098D6C: "Seek the fairy tales! Yes! Fly across the sky!", 0x098D88: "Who is he?",
    0x098D91: "Yeaaah!", 0x098D97: "To look for Usapyon!", 0x098DA5: "That's what he was born for!",
    0x098DB3: "A nice, nice guy!", 0x098DC0: "Now! Now, now, now, now!", 0x098DD4: "Chase her! Find her! Catch her!",
    0x098E19: "Bunny Hunter Dio!", 0x098E29: "(Repeat)",
    0x098E69: "Who... are you people?|(In a mumbling voice)|I do have rare items here,|but they're not exactly cheap, you know.|"
              "It's all the same to me|if you don't buy anything...|You're the ones|who'll be in trouble...|"
              "But then, that's...|just fine, isn't it?|(In a mumbling voice)|",
    0x098F01: "People who don't buy anything|don't matter to me.|(In an annoying way)|",
    0x098F20: "{03D9}1: Gold Gel (all HP)|2: Silver Gel (all TP)|3: Elixir (full recovery)|",
    0x098F56: "{03D9}1: Gold  2: Silver{01}3: Elixir  4: Kick him",
    0x098F77: "{04D9} felt like|giving him a good kick...|But he gritted his teeth|and held it back.",
    0x098FA1: "Your bag is full, you can't carry it...|What are you thinking?|(In a way that makes you|want to hit him)",
    0x098FD7: "That's {06E803} Gald.|Naturally.|It's a rare item, after all.",
    0x098FF0: "You don't have enough Gald...|What are you thinking?|(In a way that makes you|want to hit him)",
    0x09901F: "I'm Ryuichi Ishizawa,|the system programmer.|...Maybe a Gal?|...A Gal!|",
    0x09904D: "Hmm... I see you're wearing|the Gal costume!|",
    0x099062: "So you've solved every single request.|",
    0x09907A: "Except for No.28...|you've solved every single request.|",
    0x0990A1: "Well then, please go ahead...|", 0x0990B1: "The door opened.|",
    0x0990BF: "The number of requests|you've solved is {06E806}.|",
    0x0990D8: "I'm Toshihiro Kimura,|the battle programmer.|I wish I'd win the lottery...|"
              "I'd like to have, oh,|50 billion yen or so...|",
    0x09911B: "Oh, that's right. The number|of your encounters is...|{06E803}.",
    0x09913D: "I'm Kazuya Ishizuka,|and I did the parameter data.|"
              "My name is not Ishiduka.|It's Ishizuka.|",
    0x099179: "...By the way...|There's another version|of the opening credits.|",
    0x0991A6: "{03D9}It's also known as|'The Version That Even Kids|Can Understand'.|",
    0x0991C8: "Would you like to have a look?", 0x0991D6: "Then see you later!|",
    0x0991E1: "I'm Yoko Gotan,|and I did the status graphics.|"
              "The 'yo' in Yoko is written|like the 'ba' in Chiba. ...Yes!|"
              "...Because I was born in Chiba.|My sister Tomoko's 'tomo' is written|like the 'chi' in Aichi.|"
              "Because she was born in Aichi.|",
    0x099252: "The number of different costumes|you have now is {06E42B}.|",
    0x09926B: "The number of costumes|you don't have is {06E42D}.|",
    0x099282: "You have every costume there is.|",
    0x099294: "I'm Hayato Akimoto,|and I did the map graphics...|I'm so sleepy...|ZZZZZZZZ...|",
    0x0992CA: "The number of different items|you've found so far is {06E803}.|",
    0x0992E6: "The number of items|you've never seen is {06E806}.|", 0x099301: "You've found every item there is.|",
    0x099317: "I'm Hidetaka Takezaki,|and I did the battle characters.|Flat chests! Short hair!|I LOVE them!|",
    0x099349: "By the way, what about the request|where you make a song?|", 0x099367: "'{04C006}', was it!|",
    0x099372: "As for me, of course|I went for THOSE four letters!|",
    0x09938C: "I'm Midori Yaguchi, and I did|the visual graphics... yes.|"
              "I drew things like the field map|and the title screen... yes.|And also... the ending...|...yes.|",
    0x0993E5: "Let's see...|Your favorite animal is...|", 0x0993FE: "a {04C009}, isn't it?|...Yes.|",
    0x09941E: "I'm Shinji Tamura,|and I composed the original music.|"
              "Even with songs that I wrote myself,|when I hear them in the Game Boy's sound,|"
              "they feel different, and quite fresh.|Everyone, please enjoy our music.|",
    0x09948D: "I'm Motoi Sakuraba,|and I composed the original music.|"
              "I also do background music|for TV dramas and all sorts of things.|If you hear it somewhere,|think of me!|",
    0x0994DC: "I'm Toshiki Aida, and I composed|the new songs for this Narikiri Dungeon.|"
              "My favorites? Maybe the songs|of the last battle, BGM 30 and 34.|",
    0x099525: "I'm Koichi Shimamura,|and I did the sound data.|I love ramen with roast pork!|"
              "Light broth or rich broth?|Rich, of course!!|And loads of garlic!!!",
    0x09957F: "I'm Nadaki,|and I did the sound data.|Please don't turn off the sound.|"
              "Do listen to it, all right...?|By the way...|I love chocolate!|I'd like to be chocolate myself!|"
              "And so my journey goes on,|in search of tasty chocolate...",
    0x0995F8: "I'm Otaka,|and I did the sound data.|I hadn't worked on a Game Boy for a while,|"
              "so I was quite lost at first...|Somehow we got it finished,|and that's a load off my mind.",
    0x099644: "'Little Old Me's|Lovely Shop'|", 0x099658: "{04D9} punched that sign, hard!|",
    0x099670: "Ow, ow, ow, ow...|",
    0x09967B: "Hiii! Hello there!|Hold on a moment.|I'll tell you who I am...|",
    0x09969F: "From a world far, far away...|I have come...|To fight... I have come...|"
              "A playful battle girl...|who looks great in an apron dress...|",
    0x0996E5: "I'm Lilith Elron!|And here I am!|Let's see how strong you two are...|Want to have a little battle?|",
    0x099747: "Aw, that's too bad...|I wanted to show you my deadly move,|the Thunder Sword!|",
    0x099778: "Let's see how strong you two are...|Want to have a little battle?|",
    0x0997F5: "Hiii! Hello there!|Is it time for a rematch?|", 0x09980B: "Aw, looks like I win!|",
    0x099819: "You two are pretty good!|",
    0x099824: "You received {05C02D}.|You received {05C007}.|You received {05C00E}.|You received {05C01F}.|",
    0x099859: "...And now I'm off again,|to yet another world.|Well then, goodbyeee!|",
    0x099888: "Request No.28 solved!", 0x09989B: "Reward: 100000 Gald!|",
    0x0998B6: "And with that...|every single request is solved!|",
    # bank 27: the ends of the Memory Stone's explanation
    0x09C3D9: "...is lost when you resume the game.|To keep your progress, be sure to save it|at this Memory Stone.|",
    0x09C3E9: "To keep your progress, be sure to save it|at this Memory Stone.|", 0x09C404: "Be sure to save it.|",
    # banks 28 and 2A: the change of personality, the tests, the last rabbit
    0x0A1F72: "{04E803} is now|the {05E806} type!|",
    0x0AB47C: "I'm Cless.|", 0x0AB4B5: "I'm Klarth.|", 0x0AB4E4: "I'm Chester.", 0x0AB4FF: "I am Suzu.|",
    0x0AB4A8: "Go back to the title screen?",
    0x0AB85C: "{03D9}Test a battle without {04DB}?", 0x0AB872: "{04DB} left the party.", 0x0AB884: "{04DB} came back to the party.",
    0x0AB8C6: "1: A boy{01}2: A girl",
    0x0ABA5D: "{03D9}Force every costume|to be mastered?",
    0x0ABA75: "{03D9}You mastered every costume!|(But the unique skills do not grow.)|",
    0x0ABB59: "{04E803} is now|the {05E806} type!|", 0x0ABC1B: "You need at least two costumes|that you've mastered.",
    0x0ABB7F: "{04E803} changed form.|", 0x0ABC0E: "{03D9}Canceled.",
    0x0ABE2E: "What do you want!|Have you come back|to show me your power once more?|"
              "Hmph. I see that you have not forgotten|your 'fighting spirit'!|",
    0x0ABE6C: "...That is not why you came?|Then begone from here!|",
}
