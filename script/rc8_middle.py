"""Reviewed dialogue for banks 32 through 35. Shared lines recur in alternate quest branches."""

TOM = (
    "Now I know how much responsibility|it takes to own a pet.|"
    "I learned that the hard way...|Boy, did it hurt.|"
)
FISH = "It snapped your line!|But the shadow you just saw...|That had to be... the monster fish...|"
RULES = "I'm... not a bad person, zamasu.|Rules are rules, zamasu.|And I do have the loan paper, zamasu.|"
ROSE = (
    "I never stopped to think about Melissa's own dream.|"
    "What does Melissa want to be...?|What does she want to do...?|I should have thought of that...|"
    "Mothers always end up...|thinking of their children|as something that belongs to them.|"
    "'After all, I gave birth to them.'"
)
SPARK = "...What can I do|to help Mother get her spark back...?|"
MUSIC = "There are so many ways|to keep music in my life!|"
COSTUME_HINT = (
    "Looks like that's the wrong costume.|The seven question marks don't tell you|how long the name is.|"
    "Spell it just as it appears|in the change menu."
)

ENTRIES = {
    0x08686D: "Fighting as a Healer raises|Kind for boys and Caring for girls.|"
              "Fighting as a Magician raises|Dark for boys and Mean for girls.|"
              "Those are just a few examples.|",
    0x080640: "...Then again,|I have no right to scold him...|Mom gave me a really good scolding, too...|"
              + TOM + "...Please, take this.|",
    0x080701: TOM,
    0x081148: "Oh, is that so...!|Usapyon has the gold buttons.|They say that Usapyon|looks like a girl...|"
              "But is she a spirit or a monster?|Nobody knows what she really is.|",
    0x0824FF: "Dhaos had come to destroy magitech.|And there was one more thing...|"
              "He wanted to obtain the Great Harvest.|It's the source of life of the World Tree, Yggdrasill.|"
              "You could call it a seed, I suppose.|The World Tree of his own star had withered.|"
              "Dhaos sought the seed to bring it back to life.|Even if our world were to lose its mana,|"
              "all we'd lose is the power of magic and magitech.|But on his star, it was different.|"
              "Losing mana threatened the life of the star itself.|He was fighting to save his world.|"
              "And on that star, people were waiting to be saved.|To them, we were the ones who shattered their hope.|"
              "In other words, I think WE were the villains.|Of course, I don't regret what I did.|But still...|"
              "It made me think about how I see things.|I knew I could be wrong about what was right.|"
              "But it never crossed my mind|that I might be the villain.|"
              "It proves I wasn't looking at the wider world.|All kinds of people live in this world.|"
              "They all have their own ideas and their own reasons.|It sounds obvious,|but it's something we easily forget.|",
    0x0831D1: "Cress uses the Albane school's techniques.|It's not all swordplay.|"
              "Some of it is closer to fist fighting.|I guess you could call him a Brawler...|"
              "It takes a trained mind, a strong body|and real skill to master that style.|",
    0x0839D6: "Shelves of shells on the shelf.|(Now say that three times.)",
    0x083DAF: "Can you trust yourself?|Can you say that your ideas are always right?|That you are never mistaken?|"
              "Ideas change with the time and the place,|and even with your mood.|"
              "Tomorrow, you will not think as you did yesterday.|Knowing that, can you still trust yourself?|"
              "Then how could you ever trust the ideas of others!|",
    0x084987: "{03D9}{04D9} is wearing the Fisher costume.|That should make fishing a breeze!|"
              "...But then, there are days|when you don't catch anything...|Patience, patience...|",
    0x084A8A: FISH,
    0x084BA6: FISH,
    0x085927: "Ya see, the animal trainer|we had before...|had a fight with the boss, Mr. Berobon,|over his pay...|"
              "'You've been skimming my pay!' he said,|and then he was gone...|Me, I just look after the animals.|"
              "I love 'em, but...|teachin' 'em tricks...|just ain't my kind o' thing...|And anyway, when I...|"
              "gotta do somethin' in front o' people...|I get all nervous...|and slower... and slower...|"
              "So, lad... I want ya...|to be the animal trainer.|The little lass|is gonna do the dancin'...|"
              "So you're the one|who'll be the trainer, lad...|",
    0x087EB0: "Remember, 'a mind at peace'!|And now, farewell.|",
    0x088808: RULES,
    0x089373: "Now my dream can come true!|Melissa can be the best model in the world!|"
              "At least, that's what I wanted to say...|" + ROSE,
    0x089450: ROSE,
    0x089E89: "...Because I... Because I...|got sick...|Mom had to borrow money|from a guy like that?|"
              "But we paid him back what we borrowed,|and the interest, too...|And still he wants|"
              "more and more money from us...|And on top of that, {04C007}...|"
              "He changed the loan agreement|without asking us!|How can he get away with that?",
    0x08A071: "It can't be helped, zamasu...|If somebody can't pay back|the money they borrowed...|"
              "I get the shop as collateral.|That was the deal, zamasu.|" + RULES,
    0x08A84F: "Is that so...!|He bowed and scraped before a Tycoon!|Well, well... Ha ha ha ha ha ha ha!|",
    0x08B425: SPARK,
    0x08B446: SPARK,
    0x08B467: SPARK + "What!|You two have an idea?|",
    0x08B4CA: "Everyone grows old someday...|It can't be helped.|We just have to accept it.|......|......|"
              "Mother's past was wonderful, I'm sure...|But you mustn't cling to glory|that is long gone!|......|"
              "Because of who she used to be...|the mother I have now|is as good as dead!|" + SPARK,
    0x08B6C3: "I... love to sing.|If I couldn't sing anymore...|I'd...|......|......|No, even then...|"
              "I'd want to stay close to music.|I could write songs...|Or teach children how to sing...|"
              + MUSIC + "After all, songs are...|what I live for!|",
    0x08B819: COSTUME_HINT,
    0x08B914: COSTUME_HINT,
    0x08BAA2: MUSIC + "After all, songs are...|what I live for...|",
    0x08BAE2: "Thank you... both of you.|You know, I feel much better now.|......|...That's right.|"
              + MUSIC + "From now on, I'll train many singers...|And one day...|they'll be better than I ever was.|"
              "......|You know, it gives me something to live for.|Until the very moment we die,|"
              "we never stop looking for it...|Something to live for...|A meaning to our lives...|"
              "This is to thank you.|Please take it...|",
    0x08EBDF: "Um... a costume... Shall I make you one?|Um, you see, I'm... good at sewing.|"
              "I rent a corner of the item shop for my little business.|I really do... need the money...|"
              "So, if you'd like one... um... how about it?|Do you have two or more mastered costumes?|",
    0x08F494: "Tell me.|That Oopart... What on earth was it?|{03D9}1: An ancient weapon{01}2: A mysterious device",
    0x08F788: "The tablet that shows|where the treasure is has come back...|But I don't have... the strength|"
              "to go and look for it anymore.|Still, I'd like to see an Oopart,|if only once.|"
              "Would you go and find one for me?|",
}
