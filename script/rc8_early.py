"""Reviewed mixed-case dialogue for banks 25 through 30."""

_DHAOS_ADVICE = (
    "You two...|You now face your own hearts,|torn away from you.|"
    "But do not seek to erase them.|Accept that they too are you, and master them.|"
    "Joy... sorrow... anger...|There is meaning in every feeling.|"
    "Yes, even in a heart full of hatred.|Now, go...|Go and overcome your own past!|"
)

ENTRIES = {
    # Tower of Druaga. The initial periods finish the preceding item insertions.
    0x0640AD: "Step onto the chest to collect the item.|You can skip it and go to the next floor...|"
              "but you might regret it later.|",
    0x064103: "Ready? Begin!|",
    0x064125: ".|Take a look!|Better safe than sorry...|",
    0x064162: "I am Druaga!|Face me dressed as Gil and Ki!",
    0x0641B2: "A barrier blocks your way!|You can't get any closer.|Which costumes do you need to face Druaga...?|",
    0x064207: "I am Druaga!|Destruction! Destruction! Destruction!|Destructioooooon!|",
    0x064230: "I am Druaga!|Strike me down and I shall rise again!|Again and again!|",
    0x064256: "Thank you, Gil!|The demon Druaga has fallen.|When Druaga defeated me,|"
              "he turned me to stone.|At last, I can go home.|",
    0x0642AA: "(...Really getting into character.)|",
    0x064302: "(Here we go again... still in character.)|",
    0x0643EF: "(......|All that, and still...)|(...in character.)|",
    0x064426: "Step onto the chest to collect the item.|",
    0x064441: "A statue of a warrior.|Don't worry. It won't come to life.",
    0x064531: ".|One more thing about floor items...|They vanish when you leave the Tower of Druaga!|"
              "You'll have to collect them all over again.|Somewhere out there, someone can tell you|"
              "how many items you've found.|Floor items don't count toward that total.|They're special that way.|",

    # Dhaos and the twins
    0x066E38: "I do not believe that what you did can ever be undone.|My homeworld, Derris Kharlan,|"
              "came to the brink of ruin.|And I... by my own anger, hatred and pride...|Yes...|"
              "I was defeated by my own heart, and I perished.|That is a fact, carved into history.|"
              "Even if you go back in time,|it can never be changed.|......|"
              "If anything in this world can be called evil...|It is the human heart.|"
              "And the most fearsome thing of all,|the enemy that you must defeat...|It is your own heart.|"
              + _DHAOS_ADVICE,
    0x0670A3: _DHAOS_ADVICE,
    0x069A15: "The source of our world's mana...|We let it wither. We killed the Great Tree Kharlan...|"
              "And that means you're just as guilty!|Don't think that you alone get to be the good ones!|",
    0x069A7F: "Ugh... ughhh...|So you mean to defy cause and effect?|You went and beat your own past selves...|"
              "Interfering with your past selves creates a paradox.|Didn't you hear that from old Maxwell?|"
              "Now your very existence will be denied!|Now there's no place left for you.|"
              "Not anywhere in the flow of time!|You really are... such fools...|",

    # Memories of the Time Warriors
    0x06A2FB: "Chester...|If only we could argue one more time...|",
    0x06A4DB: "Yes. I was never fond of my father.|No, that's not quite right... Perhaps I hated him.|"
              "He was so lost in his research|that he neglected his family.|"
              "He would be gone for ages, searching for some flower.|Or he would shut himself up in his study for days.|"
              "I have no memory of him ever playing with me.|But more than anything...|'Was my mother ever happy?'|"
              "That thought never left my mind.|My mother was always worrying about him.|"
              "Yet his head was filled with nothing but research...|",
    0x06A60F: "But life is ironic...|I thought I hated my father.|Yet I became a scholar just like him,|"
              "though in a different field.|And now, Milard...|I put you through the same worry.|",
    0x06A808: "Nothing is closer to love than hatred.|Nothing is closer to hatred than love.|"
              "He sees in himself a trace|of the father he thought he hated.|"
              "In a way, that too is the bond of parent and child.|But...|What of those who never knew a parent?|"
              "Whom are they to love?|Whom are they to hate?|",
    0x06AB4E: "But Ami never lived to see another birthday.|The flowers bloom...|but Ami is not there...|",
    0x06AB87: "Does caring for all those children|fill the void his little sister left behind?|"
              "Is it for their sake?|Or is it for his own?|",
    0x06E6A3: "Oh my... dear me...|A rude, foolish child,|always sticking your nose in...|"
              "Quite the little bluffer too, zamasu.|Pretending to be a Tycoon...|"
              "What a naughty child you are, zamasu!|You won't fool me again, zamasu!|",
    0x06FBCB: "I am Origin...|I govern the root of all things.|What have you learned on your journey?|"
              "Show me...|and prove it to yourselves!|",
    0x070FF7: "Oh, that is right!|Now then, there is something I would like you to learn.|"
              "It is the way that time works.|'If you go back in time, you can change the past.'|"
              "Is that what you think?|Ho ho ho! I am afraid that is wrong.|Suppose you trip and hurt yourself.|"
              "So you go back to yesterday,|to tell yourself to be careful and not fall.|"
              "And there lies the problem.|Interfering with your past self creates a paradox.|"
              "Why did you think of going back in time at all?|Because you had fallen and hurt yourself.|"
              "If the you of yesterday is never hurt...|Then of course...|"
              "The you who goes back to give the warning|would not exist, either.|In other words,|"
              "even if you go back in time,|a result that has been decided cannot be undone.|"
              "To put it another way, there are parallel worlds.|'It is not the past that changes,|"
              "but the place where you are.'|That is how it works.|You two have been moving between parallel worlds.|"
              "In other words, along the axis of 'possibility'.|Worlds that might have been, and worlds that may yet be.|"
              "By rights, out of all those possibilities,|a person is allowed to be in only one.|"
              "I cannot say I approve|of all this hopping about.|Well now, that is the end of my lecture.|",

    # Valhalla Village and Ninja Village
    0x075B1A: "We're miners.|We head up into the mountains|and dig up stones for a living!|"
              "And I don't mean just any stones.|...I mean T R E A S U R E!|No matter how much we dig,|"
              "there's always more!|Heh heh heh! I can't stop laughing!",
    0x078274: "Laughter...|Know that it can leave you off guard.",
    0x0786BF: "Oh yes, that man who kept saying 'zamasu'|left something here.|A bag? A baku, you mean?|"
              "One of those beasts that eat dreams?|...No? Oh, a satchel!|Why didn't you say so...?|...Is it this one?|",
    0x079149: "Yeeeek!|You're a Tycoon, sir!|",
    0x079945: "(Please note for the third time)|A play is not only made of lines...|There are movements and feelings, too.|"
              "You speak your line while moving...|and with feeling...|and of course, without a mistake...|"
              "...Really now... It's very hard work...!|Watching it and doing it|are two very different things!|"
              "It is not easy to become an actor.|Voice actors have only their voices to work with.|"
              "That field is even harder to break into.|",

    # Dungeon tutorials and Sylph
    0x07B2E0: "About traps:|Dungeons contain many traps.|Some floors hurt when you walk,|and pitfalls drop you|"
              "to the floor below.|About clearing dungeons:|A boss waits on the final floor.|"
              "Defeat it to clear the dungeon.|You can return even after clearing it.|How to recognize a cleared dungeon:|"
              "Point to a dungeon on the world map to see its name.|A star beside the name means you've cleared it.|",
    0x07B709: "Did you hear about direct input 1|from the pig?|I will assume you did.|"
              "With direct input, try pressing A|just as the leader makes a normal attack.|"
              "The damage may change.|You may score a critical hit,|or add an element|to deal more damage.|"
              "This is a benefit|of direct input.|Try pressing A|at different times.|",
    0x07BA6E: "Cute and pretty! So very looovely!|",
    0x07BC3B: "You have shown me your courage.|You two are Narikiri.|You have a special power,|"
              "the power to become many different things.|Costumes only give that power its outer shape.|"
              "The true power lies within your hearts.|It means seeing the world through another's eyes.|"
              "Sharing their joy and their pain.|When you understand even the life|of the one you have become...|"
              "Then you will be able to bring out your true power.|The spirits you have yet to meet|"
              "will also speak of many feelings and many hearts.|First, from me, Sylph, I give you the heart of wind.|"
              "It is 'a heart that is free'.|To you, who have strong hearts and strong bodies...|"
              "May good fortune be with you always.|",
}
