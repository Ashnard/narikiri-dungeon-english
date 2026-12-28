# Glossary - Tales of Phantasia: Narikiri Dungeon

Binding for all translation and review work. Propose additions in an issue before changing a term here.

## RC8 decisions

These supersede conflicting names and limits in the historical notes below. For returning characters follow the
[English GBA dialogue](https://gamefaqs.gamespot.com/gba/582247-tales-of-phantasia/faqs/47705) and
[Bandai Namco's spelling of Cress](https://www.bandainamcoent.com/news/tales-of-30th-anniversary-interview-with-kosuke-fujishima).

| Japanese | RC8 |
|---|---|
| クレス / クラース / ミラルド | Cress Albane (Cress), Claus, Milard |
| トーティス / ミッドガルズ | Toltus, Midgards |
| アスカ / イフリート | Aska, Efreet |
| リリス＝エルロン | Lilith Aileron |
| ギル / カイ | Gil and Ki, as in [The Tower of Druaga](https://www.nintendo.com/en-gb/Games/Arcade/The-Tower-of-Druaga--279943.html) |
| まじんけん / こがはざん / ほうおうてんく | Demon Fang, Tiger Blade, Rising Phoenix |
| ダオス | Dhaos, including Dhaos Attack, Laser and Beam |
| ねっけつ / おいろけ | Fiery and Allure are traits. Charming is a resulting personality. |
| おとめ / ギャル / はっぽうびじん | Maiden is a personality, Gal is a costume, Pleaser is a personality. |
| だいしょうにん / りょうし / かくとうけんし | Tycoon, Fisher, Brawler. Preserve these names in all hints. |

Keep Dio, Mel and Klue. The four-letter pet name is a project nickname. Use Key items, Skills and Request.
Use the Great Tree Kharlan and the Great Harvest. RC8 dialogue overrides live in script/rc8_early.py,
script/rc8_middle.py and script/rc8_late.py. They use mixed case and allow apostrophes.

Sources, in order of authority:
1. Official Tales of Phantasia material (the English GBA release, Bandai Namco spelling) for anything that
   already has an official English name.
2. Our own translation of the Japanese text.
3. *Never* the 2002 GameFAQs menu guide (`ND1 Walkthrough.htm`) as a source of prose - it is a cross-check only (D2).

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Names: **series names win** (D4/D5) - the names English-speaking Tales players already know, so Mel / Dio / Klue,
  never the reference guide's Meru / Deio / Kuru-ru. Applies to every character, item and place with an established
  series spelling.
- Honorifics: **pending** - likely kept (`-san`) for the child leads.
- Name order: **pending** - Western order by default.
- Romanisation source: established Tales English names where they exist (D5), otherwise Hepburn.
- Credits: **pending** - translate unless the user prefers them left intact.
- Register / flavour: the leads are children on a make-believe ("narikiri") journey; keep the playful register, do not
  make it terse. Sound effects: `*Slam!*` caps in asterisks.
- Abbreviations: prefer shortening *wording* over breaking layout; a dialogue line holds about 28
  characters in the released variable-width build.

## Style rules
- **Write the scripts in capitals.** The build turns dialogue (D56) and menus (D57) into upper and lower case. A new name
  needs an entry in `script/casing.py`, or `script/menu_casing.py` for menus only, or it loses its capital.
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?, 、 -> , (or drop), ー -> - where it is a
  long vowel in a borrowed word.
- Two lines per dialogue page; a page break is a stored control code and every line break is a stored `0x0D`, so keep
  each line to <= 12 glyphs. **verified** (12-glyph limit in `docs/re/font.md`; stored breaks in `docs/re/text.md`).

## Voices (D63)

Translate the whole line. If it does not fit, use another page or move the line (`script/vwf_mixed_text.py`); do not cut it.
The overall tone is a classic 1990s RPG: plain, complete, slightly storybook sentences. Townspeople and the children use
contractions (I'm, can't, let's); the characters marked **formal** do not.

Use `...` only for real hesitation, a trailing thought or a dramatic pause, not wherever the Japanese has ・・・. Do not open a
page with it to continue a sentence; end the sentence and start a new one.

| Who | Voice |
|---|---|
| Narrator / house guide | **formal**, but warm: an old storybook with a dry joke now and then; talks to "you", the parent; ふしぎ ふしぎ = `How very mysterious!` |
| Dio | loud, cocky, quick: "gonna", "kinda", "Heh heh heh" |
| Mel | sensible and kind, full sentences, gently doubtful |
| Norn, the spirits | **formal**: calm, slow, solemn; no contractions, "I shall" |
| Dhaos, Pluto, the masked man | **formal**: proud and threatening; never slangy |
| Gnome, Volt, Shadow | the exceptions among the spirits: Gnome a boisterous kid, Volt buzzing with his words in capitals in brackets, Shadow broken words (`I, name, Shadow.`); Undine says "thee" and "ye" |
| Suzu | **formal**: short, reserved |
| Arche; Chester; Claus | bubbly, stretched words; rough but caring; dry, exact scholar |
| Shy tailor | hesitant, many "um..." and pauses |
| Rabbits, frogs, the merchant | the tic (`pyon`, `usausa`, `croak`, `zamasu`) in every line that has it in Japanese |

The same Japanese line gets the same English everywhere.

## Characters

Names follow D5 (series spellings). メル / ディオ / クルール are the leads from the reference guide's name list; their
spelling is settled, their in-game name table has not been found yet.

| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| メル | Mel | see name-entry width | girl, sister of Dio | Meru |
| ディオ | Dio | | boy, brother of Mel | Deio |
| クルール | Klue | | the pet/companion that helps them | Kuru-ru, Kuruuru |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| (none yet) | | | | |

## Items / skills / terms

See the [Japanese, full English and menu item names](docs/item-names.md). Keep abbreviations out of dialogue.

Menu vocabulary, cross-checked against the reference guide; the guide's wording is given where ours differs:

| JP | EN (ours) | Guide said | notes |
|---|---|---|---|
| さいしょからはじめる | Start a new game | "Reconsideration from the beginning" | 最初から始める; the guide's reading is wrong |
| つづきからはじめる | Continue | "ちゅうだんしたところからはじめる" | continue from a save |
| とくぎ | Skills | Special Skills | |
| そうび | Equipment | Equipment | |
| どうぐ | Items | Tools | |
| たいれつ | Formation | Group Arrangement | |
| さくせん | Tactics | Tactics | |
| つよさ | Status | Strength | |
| ちゅうだん | Save & quit | Break | autosaves |
| フード | Food | Food | |
| ガルド | Gald | Garudo/Gald | official Tales currency is **Gald** |
| バッジ | Badge | Badge | |
| アクセサリ | Accessory | Accessory | |
| コスチューム | Costume | Costume/Clothe | |
| くすり | Medicine | Medicine | |
| たべもの | Food | Food | item category |
| シナリオアイテム | Key item | Scenario Item | |
| きがえ | Change clothes | Changing Clothes | |
| きる / ぬぐ | Wear / Take off | Wear / Take off | |
| ぼうぎょ | Defend | Defense | |
| にげる | Flee | Run | |
| こうげき | Attack | Attack | |
| ちから / たいかく / ちりょく / すばやさ | Strength / Build / Intelligence / Speed | Vigor / Physique / Intelligence / Agility | |

## Verified on screen (not from the guide)
Read off the running Japanese ROM with the headless harness (`docs/re/emulation.md`).

| Where | JP | Notes |
|---|---|---|
| Title | `テイルズオブファンタジア` / `なりきりダンジョン` | logo; `©藤島康介 ©2000 NAMCO LTD., ALL RIGHTS RESERVED` under it |
| Title prompt | `PUSH START` | already English in the JP ROM |
| Start menu | `さいしょからはじめる` | one box with a single item; pressing DOWN does not add an item |
| Prologue p1 | `・・・子供には、おおきな` / `かわのうせいが あります。` | 子供/川; two lines per page |
| Prologue p2 | `・・・子供は、おやの` / `こうどうに まなび…` | a new sentence, not a continuation |
| Prologue p3 | `うまれたときは だれもが てんし` / `・・・まっしろな こころです。` | born white-hearted |
| Prologue p4+ | captured, not yet transcribed | `tools/research/page_probe.py N`; rule in `docs/re/font.md` |

The prologue is a bedtime-story frame (children asleep on paper boats), so narration should read as a storyteller's
voice: plain, gentle, short sentences.

The guide's readings that conflict with the screen are corrected in the table above (D2).

## Decisions from earlier batches
Terms fixed while translating bank 39, so later batches stay consistent:

| JP | English | Note |
|---|---|---|
| なりきりし | NARIKIRI | the job system; no hyphen glyph exists, so not NARIKIRI-SHI |
| きおくじん | MEMORY STONE | item |
| せいかくようそ | TRAIT | character stat |
| じんせいけいけん | LIFE EXPERIENCE | |
| たのまれごと | REQUEST | quest-board wording |
| べんりやさん | HANDYMAN | odd-job shop |
| ノルン | NORN | |
| マーテル | MARTEL | |
| アセリア | ASELIA | world name; `れき` = 暦, so "ASELIA YEAR 4408" |
| フレイランド | FREILAND | |
| せいき / じゃき | HOLY / EVIL | aura wording |
| ガルド | GALD | series currency |
| メル / ディオ / クルール | MEL / DIO / KLUE | D5 |

Notes for translators, learned in the first batch:
- `0x60`/`0x61` are the boy/girl child glyphs (男の子/女の子). They cannot be emitted in English (they are outside the
  English set), so render them BOY / GIRL. This applies **only where those bytes actually occur** - bank 40's
  「かわいい子@だよ」 uses neither.
- `0x40` is 供 (as in 子供). It is mapped, so it decodes rather than showing as `@`.
- Small katakana appear inside words and must be read from context: `0x6A` ァ (ファイアフライ), `0x6B` ィ (ウィッチ),
  `0x6D` ェ (アーチェ / ニードルシェル), `0x6F` ャ (ギャンブラー), `0x70` ュ (コスチューム), `0x71` ョ (ダンジョン),
  `0x72` ッ (フードサック).
- There is no apostrophe and no hyphen in the font, so avoid possessives and rephrase hyphenated compounds.
- `0x73` is still unidentified. Two lines (`0x9DD56`, `0x9DE1C`) are blocked on it and are deliberately not translated.

## Terms fixed while translating banks 39, 40 and 3

| JP | English | Note |
|---|---|---|
| 時空戦士 | TIME WARRIOR | |
| うんめい | FATE | not DESTINY - it cannot fit the 14-character slot |
| じゆう | FREEDOM | |
| よわたり | GET BY | |
| きめつける | JUDGE | "DONT JUDGE" |
| マイペース | OWN PACE | |
| わるくち | INSULT (label) / SPEAK ILL (sentence) | |
| しんぼうづよさ | PATIENCE | |
| ちりょく | INTELLIGENCE | **WIT** is the sanctioned short form in 4-option choice menus |
| おかね / しきんりょく | GALD in menus, MONEY where it fits | do not "fix" either to the other |
| こうきしん | CURIOUS | |
| べんしょう | REPAY | "CANT BE REPAID" |
| しらばっくれ | ACT DUMB | |
| なおす | FIX | |
| がくしゃ | SCHOLAR | |
| ぼうけんか | ADVENTURER | |
| うえきばち | FLOWERPOT | |
| ハーフエルフ | HALF ELF | no hyphen glyph |
| けろ | CROAK | the frog's tic; RIBBIT does not fit |
| フードサック | FOOD SACK | |
| よびな | CALL NAME | よびなを かえる = CHANGE NAME |
| きがえる | DRESS UP | |
| 「Xが、はなしかけてきました」 | X SAYS HELLO. | appears 11x in bank 40; keep identical everywhere |

Job and costume names (bank 3) are in `script/translations.txt` at `0x00C2xx`/`0x00C4xx`. **Bank 9 contains a second
copy of the same list behind a `▼` prefix and must reuse these exact strings** - that is a hard consistency
requirement, not a preference.

The twelve address titles are DAD / PAPA / BIG BRO / OLD MAN / MOM / MAMA / BIG SIS / BOSS / LORD / MY DEAR /
GRAND ONE / GREAT LEADER.

## Places (Aselia wiki cross-check)

The wiki article `Tales of Phantasia: Narikiri Dungeon` (fetched 2026-11-15) gives the established English proper
nouns. The ones our text uses:

| JP | EN (ours) | Wiki | Note |
|---|---|---|---|
| アセリア | ASELIA | Aselia | world name |
| ユークリッド | EUCLID | Euclid | village |
| オリーブ | OLIVE | Olive | village |
| ヴァルハラ | VALHALLA | Valhalla | town/village |
| デリス・カーラーン | DERRIS KHARLAN | Derris-Kharlan | the font has no hyphen; the space is the documented compromise |
| パレス・グドラ | PALACE GUDORA | Palace Gudora | was PALESGUDRA |
| パレス・セダム | PALACE SEDAM | (not named in the article) | was PALESSEDAM; パレス = Palace |
| ユグドラシル | YGGDRASILL | Yggdrasill | was YGGDRASIL (one L) |
| カーラーンの大樹 | KHARLAN TREE | Kharlan Tree | |
| ミッドガルズ | MIDGARD | (not named in the article) | was MIDGALDS; the user's ruling (D33) fixed the shared spelling |

## Historical wiki cross-check (superseded by RC8)

Source: <https://aselia.fandom.com/wiki/Tales_of_Phantasia:_Narikiri_Dungeon>.

| JP | Ours | Wiki | Ruling |
|---|---|---|---|
| クルール | KLUE | Couleur | **Keep KLUE.** The name-entry screen's field is 4 characters; Couleur is 7 and cannot be typed. KLUE is the 4-character display name; the full name is recorded here. Changing the ROM would also desync the player's saved name. |
| クレス | CLESS | Cress Albane | The earlier rationale was incorrect. RC8 uses Cress. |
| バンディ | BANDI | Bandi | **Changed** BANDY -> BANDI in the Meltia/Dios/GENERAL lines. |
| パレス・セダム / パレス・グドラ | PALACE SEDAM / PALACE GUDORA | Palace Gudora | **Changed** PALESSEDAM/PALESGUDRA; パレス is "Palace", not "Paless". |
| ユグドラシル | YGGDRASILL | Yggdrasill | **Changed** the one-L spelling in the two dialogue lines and the manual note. |
| 魔科学 | MAGITECH | magitechnology | **Changed** MAGIC SCIENCE -> MAGITECH; the wiki's full word does not fit the fixed columns, and MAGITECH is the recognised short form. |
| ノルン / ディオス / メルティア / アーチェ / ミント / チェスター / クラース / すず / ダオス | NORN / DIOS / MELTIA / ARCHE / MINT / CHESTER / **KLARTH** / SUZU / DHAOS | same | **Changed** CLAUS -> KLARTH (D33). `08246E` uses `KLART` because the 29-byte slot cannot take the H; every other row spells KLARTH. |

## Historical name-consistency sweep (D33, superseded by RC8)

One spelling per unique name. These were the variants the review found in the corpus:

| JP | Canonical | Was | Where / note |
|---|---|---|---|
| クラース | KLARTH (KLART at `08246E`) | CLAUS | 17 rows; D33 |
| ミッドガルズ | MIDGARD | MIDGALDS | `08609C`, `0861AF` |
| アルカジーナ | ARKADINA | ARCAGINA | 6 rows; the Chekhov *Seagull* allusion (her son is TREPLEV) |
| アリサ | ARISA | ALISA | `0269CB` (`GRANNY TO ARISA`) |
| アルベイン流 | ALBANE | ALBAIN | `0831D1` (Cless's family style) |
| ビリリンリン | BIRIRIN | BIRIN / BIRINRIN / BIRIRIN | 5 mascot lines; the longest form that fits every slot |
| ヴァルハラ町 | VALHALLA TOWN | SKY ALHALA TOWN | `0987E2`; the JP is すずの時空、ヴァルハラ町 |
| ロバート | ROBERT | AMROBERT | `075DE3`; "I AM ROBERT", not a name |
| 防御 | DEFENSE | DEFENCE | `09CDFC`; the other two rows already use DEFENSE |

The four gameplay terms in the article (Petit LMBS, magitechnology, mana, Parent) are lore/prose, not menu labels; the
in-game text already uses MANA and MAGITECH.
