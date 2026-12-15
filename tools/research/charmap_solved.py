"""charmap_solved.py: the code table, built from verified blocks, with the proof that produced it.

HOW IT WAS PINNED (no guessing left)
  1. Cut the drawn glyphs out of the frame, converted each back to a 16-byte GB tile, and searched ROM. Every glyph
     matched exactly one 16-byte tile in a run at 0xA9D0B - the game's font sheet (`font_hunt.py`, `sheet_slices.py`).
  2. Read the sheet by index: index 0x01 = 'A', 0x71 = あ, 0x75 = お, 0x77 = き, 0x85 = な, 0x86 = に, 0x8A = は,
     0x9D = ん, 0xA3 = 子, 0xA4 = 人. The run is standard hiragana order with を omitted: あ=B1 … わ=DC, ん=DD.
  3. Proof on the game's own strings - each of these is a VERBATIM ROM string that now decodes correctly:
       0x0B432 "もうありません"   0x0B49B "すてますか?"   0x0B4AA "いれますか?"
       0x0B5BD "おわりますか?"   0x0B596 "なりました"     0x0B4EB "あまりあわない"
  4. The remaining codes in this table were read off strings the decode made readable, e.g. "きがえ・しますか?"
     has to be "きがえをしますか?" (0xA6 = を), and "つかえません" beside "ここ<14>は" makes 0x14 = で.

STILL UNKNOWN: most kanji, some small kana, and codes 0x00-0x1F beyond those listed. `decode()` prints them <XX>.

TRANSLATION CONSEQUENCE: the font is UPPERCASE ONLY (0x41-0x5A = A-Z, no lowercase glyphs), and every English
string the game ships is uppercase. English text must be written in capitals.
"""
from pathlib import Path

HIRA = ("あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほ"
        "まみむめもやゆよらりるれろわん")     # を omitted; verified against the sheet
KANA_BASE = 0xB1

# Katakana run: codes 0x74..0xA0, standard order with ヲ omitted (exactly like を in the hiragana run below).
# Proof: "フレイランド" decodes correctly only when ン = 0xA0 (フレイラヲド was the wrong reading).
KATA = ("アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモ"
        "ヤユヨラリルレロワン")
KATA_BASE = 0x74

# Katakana dakuten/handakuten, codes 0xE7..0xFF. Same order as the hiragana block below: the パ行 comes BEFORE the
# バ行 in this font (proven for hiragana by ことば/ばんぶつ, see calibrate_kana.py / calibrate_small.py).
KATA_DAKU = "ガギグゲゴザジズゼゾダヂヅデドパピプペポバビブベボ"
KATA_DAKU_BASE = 0xE7

EXTRA = {
    0x01: "、", 0x02: "。",
    # The low block is NOT plain ASCII. These were read off the font sheet and confirmed by rendering probes;
    # they override the ASCII identity that the rest of 0x20..0x7E otherwise has.
    # 0x3B is 剣, 0x22 is 絵, 0x2C is ー. All three were mapped to graphical marks (✕ and ^), which made real words read
    # as noise: しょしんしゃの剣 (0xC75E) decoded as "しょしんしゃの✕", 剣術道場 as "✕じゅつ どうじょう", and the laugh
    # らーららー (0x8337F, bytes D7 2C D7 D7 2C) as "ら^らら^". A translator agent proved them from context; 剣 is
    # confirmed independently by the already-shipped "BEGINNER SWORD" for 0xC75E.
    0x22: "絵", 0x23: "▼", 0x24: "♪", 0x26: "&", 0x27: "♥", 0x2C: "ー", 0x2E: ",", 0x3B: "剣",
    0xDE: "時", 0xDF: "空",
    # 0xE6 is ヴ, not a second 空. The duplicate was the tell: 0x745FD is `E6 6A 9C 8D 9A`, five glyphs, which reads
    # ヴァルハラ (Valhalla) - a real place in the game (ヴァルハラへいげん = Valhalla Plains, and bank 3 dates read
    # "4408年 ヴァルハラ"). Mapping it as 空 produced the nonsense 空ァルハラ that appeared as a place name everywhere.
    0xE0: "戦", 0xE1: "士", 0xE2: "争", 0xE3: "子", 0xE4: "人", 0xE5: "闇", 0xE6: "ヴ",
    # 供. Read off the glyph sheet, and the prologue proves it: "、、、子@には、おおきな、かのうせいが" = 子供には.
    # It must be mapped explicitly, otherwise the ASCII identity table hands translators a literal "@", who then drop it
    # as punctuation and lose the word - which is exactly what happened before this was pinned.
    0x40: "供",
    # 男 and 女, proven from words rather than from the sheet: 「…する男。」 and 「…する男の子」 in bank 5, and the
    # prologue's 「男の子と 女の子の、ふたごです」. Without these the identity map shows a backtick and a lowercase "a",
    # which translators read as punctuation or dropped entirely.
    0x60: "男", 0x61: "女",
    # 0x63-0x69 are not letters either: they are the UI/menu symbol set, read off the font sheet.
    #   63 ○   64 ✕   65 ↑   66 ↓   67 →   68 ←   69 ≡
    # These were the last unidentified codes. They are also why machine code used to decode as plausible Japanese -
    # a Z80 stream lands on arrows and circles as often as on kana.
    0x63: "○", 0x64: "✕", 0x65: "↑", 0x66: "↓", 0x67: "→", 0x68: "←", 0x69: "≡",
    # 特 技 村 町 塔. Read off the font sheet (tiles at 0xA9D0B, index = code - 0x40) and confirmed by context:
    # オリーブ] is "Olive Village", ]人の集会所 is the village hall, and ドルアーガの_ is the Tower of Druaga.
    # The ASCII identity map had these as [ \ ] ^ _ , so every 村/町/塔 and every とくぎ in the text read as punctuation
    # and translators dropped them - the same failure as 0x40 供, 0x60 男 and 0x61 女.
    0x5B: "特", 0x5C: "技", 0x5D: "村", 0x5E: "町", 0x5F: "塔",
    0xA2: "「", 0xA3: "」",
    0xA4: "、", 0xA5: "・", 0xA6: "を",
    0xA1: "。",     # the full stop the game actually draws (verified by rendering probe)
    # Small katakana: an ordered run ァィゥェォャュョッ at 0x6A-0x72, read from the words that use them -
    # ファイアフライ (0x6A ァ), ウィッチ/ウィザード (0x6B ィ), ニードルシェル (0x6D ェ), ギャンブラー (0x6F ャ),
    # コスチューム (0x70 ュ), ダンジョン (0x71 ョ), フードサック (0x72 ッ). 0x6C ゥ and 0x6E ォ are set from the same
    # run rather than from a word in this dump.
    0x6A: "ァ", 0x6B: "ィ", 0x6C: "ゥ", 0x6D: "ェ", 0x6E: "ォ",
    0x6F: "ャ", 0x70: "ュ", 0x71: "ョ", 0x72: "ッ",
    # 年, read off アセリアれき4408b = "ASELIA YEAR 4408".
    0x62: "年",
    # 死, proven from four words in bank 29: うえ<73>にしちゃった = 飢え死に ("starved to death"),
    # せがれが <73>んだことを = 息子が死んだこと, <73>んだら、ほねになる = 死んだら骨になる,
    # <73>んじゃった = 死んじゃった. It is a glyph, not a control - the tile at 0x73 draws 死 too.
    0x73: "死",
    0xB0: "ー",
}
# Small kana, codes 0xA7..0xAF. Derived from words, not from glyph shapes:
#   ゃ = 0xAC (じゃ), ゅ = 0xAD (きゅう), ょ = 0xAE (しょう - 302 hits), っ = 0xAF (まって - 69 hits).
# 0xA7..0xAB follow the standard order ahead of them: ぁ ぃ ぅ ぇ ぉ.
SMALL = "ぁぃぅぇぉゃゅょっ"
SMALL_BASE = 0xA7

# Hiragana dakuten block, codes 0x07..0x1F. Order verified from real words, NOT from the glyph pictures:
#   が = 0x07 (ありがとう / きがえ / TPがたりません), げ = 0x0A (げんき), で = 0x14 (それでは),
#   ば = 0x1B (ことば), ぶ = 0x1D (ばんぶつ = 万物). So だ行 ends 0x15, then パ行 0x16..0x1A, then バ行 0x1B..0x1F.
DAKU = ("\u0000\u0000\u0000\u0000\u0000\u0000\u0000"        # 0x00..0x06 (blank / control)
        "がぎぐげご"                                        # 0x07..0x0B
        "ざじずぜぞ"                                        # 0x0C..0x10
        "だぢづでど"                                        # 0x11..0x15
        "ぱぴぷぺぽ"                                        # 0x16..0x1A
        "ばびぶべぼ")                                       # 0x1B..0x1F

# 0x20..0x7E are ASCII (verified). 0x0D is じ, NOT a line break - the engine wraps text itself.
TEXT = {0x00: ""}


def build():
    m = {b: chr(b) for b in range(0x20, 0x7F)}      # ASCII identity (verified: NAMCO / BGM01 / START)
    for i, ch in enumerate(DAKU):
        if ch != "\u0000":
            m[i] = ch
    for i, ch in enumerate(HIRA):
        m[KANA_BASE + i] = ch
    for i, ch in enumerate(KATA):
        m[KATA_BASE + i] = ch
    for i, ch in enumerate(KATA_DAKU):
        m[KATA_DAKU_BASE + i] = ch
    for i, ch in enumerate(SMALL):
        m[SMALL_BASE + i] = ch
    m.update(EXTRA)
    m.update(TEXT)
    # These codes are NOT the ASCII characters the identity map would suggest: the font draws kana, kanji or UI
    # symbols there. Leaving them mapped as ASCII made machine code decode as plausible-looking "Japanese" ("g*fャ"),
    # which is how ten Z80 instructions in bank 3 were exported to a translator as dialogue.
    #
    # Every code in 0x20-0x7F is now identified from the font sheet:
    #   0x41-0x5A  A-Z            0x5B-0x5F  特 技 村 町 塔
    #   0x60-0x62  男 女 年        0x63-0x69  ○ ✕ ↑ ↓ → ← ≡
    #   0x6A-0x72  ァィゥェォャュョッ   0x73   死
    #   0x74-0xA1  katakana (KATA_BASE) and beyond
    # so nothing is left for the identity fallback to get wrong.
    for code in range(0x63, 0x6A):
        m.pop(code, None)
    m.update({0x63: "○", 0x64: "✕", 0x65: "↑", 0x66: "↓", 0x67: "→", 0x68: "←", 0x69: "≡"})
    return m


CMAP = build()

# Control codes are NOT all the same width, and getting it wrong corrupts the following glyph.
#
#   0x03  2 bytes - proven by arithmetic on 0xA1BCC: 28 bytes, exactly 26 glyphs on screen, the two missing bytes
#         being `03 D9`, which draws the "・・・" pause.
#   0x05  3 bytes - proven by the real string at 0xB443: `05 E8 FD CA` renders FOUR glyphs (ぶぎ ‐は). Four glyphs
#         from four bytes means nothing was skipped, so `05 E8 FD` is consumed as one unit and `CA` (は) is text. A
#         two-byte reading would predict two glyphs for `FD CA`, which is not what appears.
#   0x04  2 bytes (04 DB inserts the player's name as one character, probed on screen).
#   0x06  3 bytes - proven by three counter lines where the byte after the pair completes the word:
#             0x98FD7  `06 E8 03` + E7 ルド    -> ガルド    ("N Gald")
#             0x9911B  `06 E8 03` + B6 い      -> かい      ("N times")
#             0x992CA  `06 E8 03` + BC ゅるい  -> しゅるい  ("N kinds")
#         A 2-byte reading leaves "ルド" / "い" / "ゅるい" as the start of a word, which is not Japanese.
#
# They are rendered as <03D9> / <05E8FD> / <06E803> so a translation can preserve them byte for byte. Use
# CONTROL_WIDTH rather than a set: treating 0x05 or 0x06 as 2 bytes makes the game eat the next character.
CONTROL_WIDTH = {0x03: 2, 0x04: 2, 0x05: 3, 0x06: 3}
CONTROL = set(CONTROL_WIDTH)

# Banks that hold text strings: found by the v009m layout diff (tools/research/patch_hint.py) and then confirmed by
# counting decodable Japanese runs bank by bank. Single source of truth: extract.py, tl_batch.py and roundtrip.py all
# import it, so a bank can never be extracted by one and missed by the other.
#
# Bank 71 is deliberately NOT here. It is mostly compressed artwork plus 867 24-bit pointer records, and although it
# holds a genuine table of attack names at 0x11F7CA (たたく, つるぎ, パンチ, フライパン, にんじゃとう…) the surrounding
# data decodes to plausible-looking kana and gets exported to translators as if it were dialogue. Those names need a
# targeted pass driven by the pointer table, not a blind scan; see docs/re/text.md.
# Banks that hold real text. Chosen by reading sample strings and by counting how many contain a Japanese verb ending
# (です/ます/ました/ません/ください), which is the cheapest reliable "this is prose" signal. The v009m layout diff alone
# was not enough: it also touched banks that hold only code or compressed art.
#
#   confirmed by successful batch translations: 2, 3, 5, 9, 39, 40
#   confirmed by prose density: 29 (68 verb endings), 36 (85), 38 (119)
#
# Deliberately excluded, with the evidence, so nobody re-adds them:
#   1 (code), 11, 12, 70, 79  - 'ごドコ戦チケ戦ツキ戦スク戦オ', 'ぐ6O▼6お▼6供ち士サパ'
#   71 - compressed art plus the name pointer tables (D9)
#   4  - 1 verb ending in 355 strings; samples are '、<050911>づぱぽ', 'ずでごぜぜぜぜ…'
#   35 - 27 verb endings in 519 strings; samples are '▼✕▼ぼべ !', 'た<06D8>りりりた✕り'
#   42 - 23 verb endings in 545 strings; samples are '  、年、 、年、 そ', 'ュュぎぎぎぎ00'
# 35, 42 and 79 were dropped for low prose density, which was a mistake: they mix genuine dialogue
# (ユークリッド村です, セーブモードに はいりますか?, タイトルにもどりますか?, だれもいません) with graphics.
# The filters reject most of the junk, so the real lines are worth having.
# 25, 32 and 34 were missed entirely, and they hold substantial real text: bank 25 the Tower of Druaga menus and save
# prompts, bank 32 Tortis Village (ここは、トーティス村です / トムのいえ), bank 34 Valhalla town dialogue. A savestate from the
# user landed on an untranslated caption, which is how this surfaced - the earlier "every string is translated" claim
# was only ever true of the banks listed here, and the list was wrong.
TEXT_BANKS = (2, 3, 5, 9, 25, 26, 27, 28, 29, 30, 32, 33, 34, 35, 36, 38, 39, 40, 42, 79)

# Two banks are mostly graphics with a small prose island. There, "plausible text" is not enough - a string must read
# as a sentence to count, or the artwork around it comes along too. The marker is a Japanese verb ending.
PROSE_ONLY_BANKS = {26, 27, 28, 35, 42}
PROSE_MARKERS = ("です", "ます", "ました", "ません", "ください", "でしょう", "なさい", "ですか")


def is_prose(run):
    """True when the decoded run contains a Japanese verb ending."""
    text = decode(run, 0)
    return any(m in text for m in PROSE_MARKERS)


def needs_prose(addr):
    """True for a bank where only sentence-like runs count as text (see PROSE_ONLY_BANKS)."""
    return addr // 0x4000 in PROSE_ONLY_BANKS

# Where a bank's text actually stops. Several banks keep data after their dialogue - script bytecode, index tables,
# opcode streams - and that data decodes to plausible kana, so a bank-wide scan exports it to translators as if it
# were lines. The end offsets below were found by reading the data structure, not by guessing:
#   bank 39: 0x9DF17 is `28 02` followed by fixed 4-byte records whose 16-bit second word rises monotonically
#            (0x03E4, 0x03ED, 0x03F9, 0x0405, ...), i.e. a script/offset table; 0x9E0FE onward is an opcode stream.
#            The last real line is at 0x9DF0C and 0x9DF0D is graphics marks, so text ends there.
#   bank 2:  0x8000-0xB42C is code and data; 0xB417-0xB42C is one function ending `6F 26 00 09 7E C9` (...; LD A,(HL);
#            RET), so the first text byte is 0xB42D and the last string ends at 0xBA22; 0xBA2A onward is zero fill.
#   bank 9:  0x024000-0x0253FF is code plus binary data (all ten GB-invalid opcodes appear, and the "strings" there end
#            on instruction operands). The real name list starts at 0x025556.
TEXT_REGIONS = {
    2: ((0x00B42D, 0x00BA29),),
    # Bank 3 opens with code (0xC089-0xC175 is Z80) and a symbol/noise block; the job and costume name tables start
    # at 0xC218. Before this bound the batch opened with "<03DC>↑ド↑ざ↓✕↓:↓S↓…", which is artwork, not text.
    3: ((0x00C218, 0x00FFFF),),
    # Player screenshots showed the status-screen character/pet descriptions still in Japanese. They are real strings in
    # bank 5 from 0x14B0D to 0x14DC5 (e.g. 0x14D53 "ぼくらの、たのもしいなかま。いらうことを すなおにきくぞ!"), just past the
    # old 0x14A60 bound. Found with tools/research/bounds_gap2.py, which strips control tokens before judging a run.
    5: ((0x014580, 0x014A60), (0x014B0D, 0x014DC5)),
    # Bank 9's item text ends at 0x26EF0; from 0x26EF9 the ROM is Z80 code (C9 21 56 63 CD F7 04), which the decoder
    # rendered as kana. A translator agent refused three rows there and spotted a fourth (0x26F9C) outside its batch.
    9: ((0x025400, 0x026EF0),),
    # Bank 29's text ends at 0x76AFC. 0x76AFD starts a 4-byte-record string pointer table (02 02 10 04, 02 01 2A 04,
    # with ascending addresses) and 0x76B49 is SM83 code, which the decoder renders as kana noise. A translator agent
    # refused 99 rows there and identified both structures.
    # Bank 29 also has a small block past its old bound: dungeon room names and prompts at 0x77437-0x77580
    # (e.g. 0x077443 "<03D9>だいちのどうくつ、じゅんびしつ", 0x07747D the save prompt).
    29: ((0x074000, 0x076AFC), (0x077420, 0x0775A0)),
    # Bank 33 has TWO text areas. Dialogue ends at 0x86B13; from 0x86B14 it is code and data (`21 02 02 D4 03…`), and a
    # second block of menu, trial and recipe text runs at 0x87D07-0x87FFF. One range per bank either exposed 89 rows of
    # code (a translator agent refused them) or hid the second block entirely.
    33: ((0x084000, 0x086B13), (0x087D07, 0x087FFF)),
    # Bank 38's text ends at 0x998D0. From 0x998D1 it is a 4-byte-record pointer table (0x10C7, 0x10D5, 0x10D9
    # ascending) followed by SM83 code (0x9A593 = LD (0xC808),A / LD A,(C000)), with the longest 0x00-free run being
    # 1181 bytes. A translator agent refused all 69 rows there and reported that the extract carried the same tail,
    # so insert.py would have accepted English over it.
    # Banks 35, 42 and 79 are mostly graphics, but each keeps a block of real dialogue. Bounds taken from a
    # prose-density scan (strings containing です/ます/ました/ません/ください):
    #   bank 35: 0x8E800-0x8FBFF  (ここは、ユークリッド村です。 / セーブモードに、はいりますか?)
    #   bank 42: 0xAB400-0xABFFF  (ミントです。 / タイトルにもどりますか?  - the menu help text)
    #   bank 79: 0x13DF00-0x13FFFF (だれもいません)
    35: ((0x08E800, 0x08FBFF),),
    42: ((0x0AB400, 0x0ABFFF),),
    38: ((0x098000, 0x0998D0), (0x09AC00, 0x09BD00)),
    39: ((0x09C000, 0x09DF0D),),
    # Banks 25 and 32 were added late and had no bounds, so they carried hundreds of rows of data as "untranslated
    # text" - three translator agents independently refused blocks of it and proved each from the raw bytes, the same
    # way banks 3, 9, 29, 33, 38 and 40 were bounded.
    #   bank 25 (the Tower of Druaga): 0x64A39-0x64E6E is a script table, 0x652F1-0x65643 is a mirrored copy of it,
    #     0x65647-0x65B8A starts with real opcodes (`53 02 F0 00 79 02`), and 0x65F6E-0x66204 is table data.
    #   bank 32 (Tortis Village): real text ends at 0x813A3; 0x813AE-0x81C9C is a kana-noise table of ascending
    #     16-bit values, and text resumes at 0x81F4D (`よう!、クレスが...`).
    25: ((0x064000, 0x064A38), (0x064E6F, 0x0652F0), (0x065BA3, 0x065F62), (0x066205, 0x066218),
         (0x0663AE, 0x066780), (0x066C4B, 0x0672E9)),
    32: ((0x080000, 0x0813A3), (0x081F4D, 0x083FFF)),
    # Bank 34's dialogue ends at 0x8BE2F; from 0x8BE30 it is a kana-noise table carrying broken control codes
    # (<06><06>, <06FE04>), refused by two separate translator agents.
    34: ((0x088000, 0x08BE2F),),
    # Bank 40's story text ends at 0x0A2D1E. From 0x0A2D7A the extract was reporting pointer tables (0x0A2D70 begins
    # `97 00 23 02 0A CA 08 02`) and code (0x0A2E63 = `C0 2E 16 D8`); a translator agent refused 71 rows there.
    40: ((0x0A0000, 0x0A2D1E),),
    # Banks 27 and 28 were missing from TEXT_BANKS entirely, so a whole block of the game shipped untranslated: the chest
    # message tail at 0x06F154 (a user screenshot showed an English item name followed by Japanese) and the Arcana card
    # messages at 0x06CC2E / 0x071293. Bounds from a prose-density scan (tools/research/prose_scan.py, strings containing
    # です/ます/ました/ません/ください/でしょう/なさい), the same method used for banks 35/42/79:
    #   bank 27: 65 prose strings, all inside 0x6C800-0x6FFFF (e.g. 0x06CCB0 とびらが、ひらきました。)
    #   bank 28: 55 prose strings, all inside 0x70C00-0x73FFF (e.g. 0x071320 「ふしぎなつぼ」が、かがやきました。。)
    # Both banks are mostly graphics, so PROSE_ONLY_BANKS gates them: a run must read as a sentence.
    27: ((0x06C800, 0x06FFFF),),
    28: ((0x070C00, 0x073FFF),),
    # Bank 26 was also missing. A sweep of every uncovered bank (tools/research/sweep_banks.py, prose markers) found it to
    # be the only one with real dialogue left: 18 prose strings, all inside 0x69800-0x6AFFF (e.g. 0x0699BF the save prompt,
    # 0x069C02 人は、あやまちをおかすように…). The other uncovered banks produced only graphics noise.
    26: ((0x069800, 0x06AFFF),),
    # Bank 79 holds the MENU text: a player screenshot of the status screen showed とくぎ / そうび / どうぐ / たいれつ /
    # さくせん / つよさ / ちゅうだん still in Japanese, and a byte search put them here at 0x13DF91
    # ("とくぎ   どうぐ、こうげき  さくせん、ぼうぎょ  にげる"). The bounds below were already recorded in the notes above
    # but the bank was never added to TEXT_BANKS, so the text was never extracted. Everything before 0x13DF00 is graphics.
    79: ((0x13DF8A, 0x13E190),),
}


# Addresses that decode like text but are not: translator agents proved each one from the raw bytes, and without this
# list `tl_batch.py` re-issues them in every new batch for that bank.
#   0x00C426, 0x00D7A4  pointer records (real bytes `c5 d8 b7 d8 bc`)
#   0x00C5E0            not a standalone string: the run starts earlier, so English cannot be placed here
#   0x025C9D, 0x025CC6  16-bit address tables (values 0x5E99, 0x5F81, ...)
#   0x025E76            a pointer table glued to the real string, which starts at 0x025E99
BAD_STRINGS = {0x00C426, 0x00D7A4, 0x00C5E0, 0x025C9D, 0x025CC6, 0x025E76,
               # bank 3: a 16-bit pointer table into the bank (0x57A4, 0x57B0, 0x57BF, ascending) that runs for 409
               # bytes up to where the real text begins; writing English there overwrites pointers.
               0x00D616,
               # bank 3: 16-bit pointer tables whose values step by each neighbour string length
               0x00E978, 0x00EA81,
               # table/tail data agents proved is not text: 16-bit record tables and 4-byte control-only records
               0x00FA35, 0x00FA45, 0x00FA4A, 0x00FA4F, 0x00FA54,
               0x01458A, 0x0145A7,
               0x07BF94, 0x07BFB2, 0x07BFD2, 0x07BFE5,
               0x093D63, 0x093E25, 0x093E45, 0x093E65, 0x093E85, 0x093EA5, 0x093EC5,
               0x093EED, 0x093F23, 0x093F76, 0x093FAD, 0x093FE3, 0x093FEC, 0x093FF3, 0x093FFA}


def is_known_data(addr):
    """True for addresses on the exclusion list above."""
    return addr in BAD_STRINGS


# Some runs begin with a **length-prefixed data record** that happens to decode as kana, and the text starts after it.
# The extractor happily starts the string at the run's first byte, so a translation then overwrites the record. That is
# what broke the chest event: the run at 0x9AC0D is `2f` (the length) + 17 bytes of record data + the line
# `ここは、マーテルのへや です。`, and `MARTEL ROOM.` written from 0x9AC0D destroyed the record. The scene's graphics
# walker then read a 0x00 as a record length, and the copy routine treats 0 as 65536 bytes, so the copy ran off the end
# of the address space, through the stack and the MBC registers (docs/status.md, "the chest crash").
#
# Map: run start -> how many leading bytes are data. `extract.py` starts the string after them, so the record stays
# untouched and the English only ever lands in the text cells.
DATA_PREFIX = {
    0x014D53: 12,   # six status-description pointers; first target is 014D5F
    0x064E7C: 3,    # six map records point to text at 064E7F, past 2A 04 F0
    0x065BA3: 3,    # six map records point to 065BA6, past 70 03 F0
    0x0663BD: 3,    # six map records point to 0663C0, past 76 03 F0
    0x066C4F: 20,   # six map records point to 066C63, past the graphics/data record
    0x09AC0D: 18,   # `2f` + 17 record bytes, then `ここは、マーテルのへや です。` + 0x02 + 0x00
}


def data_prefix_length(addr):
    """How many leading bytes of the run at `addr` are a data record rather than text (0 when it is plain text)."""
    return DATA_PREFIX.get(addr, 0)


def in_text_region(addr):
    """True when `addr` falls in one of a bank's text ranges, or in a bank with no recorded bounds.

    A bank can hold more than one text area separated by code: bank 33's dialogue ends at 0x86B13, then there is code
    and data, and a second block of menu/trial text runs at 0x87D07-0x87FFF. A single range per bank would either
    expose the code or hide the second block.
    """
    for bank, ranges in TEXT_REGIONS.items():
        if bank * 0x4000 <= addr < (bank + 1) * 0x4000:
            return any(lo <= addr <= hi for lo, hi in ranges)
    return True


def pointer_prefix_length(data, addr):
    """How many bytes of the run at `addr` are a 16-bit address table glued to the front of a real string.

    A second pointer format exists: consecutive 2-byte little-endian window addresses (0x4000-0x7FFF), which is how a
    0x4000-window pointer is written. Some tables have no 0x00 between them and the string they point at, so the
    extractor sees one long "string" whose first bytes are the table. Writing a translation there would overwrite the
    table.

    Bank 5 is the case that exposed this:
        0x14798: 9E 47 A4 47 A9 47 | C1 AD ...   -> 3 pointers (0x479E, 0x47A4, 0x47A9), text starts at 0x1479E
        0x147AD: 21 pointers (0x47D7 ... 0x4A5D) -> text starts at 0x147D7
    Both were handed to me by a translator agent that refused to translate the table.

    The targets must actually point at strings: without that check, ordinary katakana satisfies the shape by accident -
    ▼アクアメイジ is 23 74 7B 74 95 75 ED, whose first three byte pairs (0x7423, 0x7B74, 0x7595) are all in the window
    range and all resolve inside the bank, so a shape-only test ate a job name.

    Returns the number of leading bytes that are pointers (a multiple of 2), or 0 when the run does not start with one.
    """
    end = data.find(b"\x00", addr)
    if end < 0:
        return 0
    run = data[addr:end]
    bank = addr // 0x4000
    # アルカナカードを... begins with three byte pairs that coincidentally look like valid big-endian
    # pointers. Their targets are unrelated text inside the bank, so the generic heuristic used to discard
    # アルカナー and export only the suffix. The game starts these reward messages at `addr`.
    # Misty's reading follows the same noun with 22 instead of a line break.
    if run.startswith(bytes.fromhex("74 9c 79 88 79 b0 f5 a6")):
        return 0
    # Two byte orders exist. Bank 5's tables are little-endian (9E 47 = 0x479E). Bank 3's are big-endian
    # (73 11 = 0x7311, values stepping by each neighbouring string's length). Trying only little-endian found nothing
    # there, so the table came out as one giant "string" and the real lines inside it were never extracted.
    for little in (True, False):
        count = 0
        i = 0
        good_targets = 0
        values = []
        while i + 2 <= len(run):
            value = (run[i] | (run[i + 1] << 8)) if little else ((run[i] << 8) | run[i + 1])
            if not 0x4000 <= value <= 0x7FFF:
                break
            target = bank * 0x4000 + (value - 0x4000)
            if target < len(data) and _starts_a_string(data, target):
                good_targets += 1
            values.append(value)
            count += 1
            i += 2
        # Three pointers minimum. Two was enough to misfire on `!イシュラント` (0x25A5E), whose first four bytes
        # (21 75 7F 70) parse as two in-window values that both land on plausible text. And EVERY pointer must land
        # on a string, otherwise it is just text that looks like addresses.
        #
        # The pointers must also be DISTINCT. A table addresses different strings, so repeated values are a shape
        # coincidence: bank 34's `76 8F 76 8F 76 8F` (a laugh, ウフウフウフ) parses big-endian as 0x768F three times,
        # whose single target happens to look like text - that shifted five real strings 6 bytes late, so the
        # untranslatable laugh prefix appeared in their Japanese and the game still pointed at the earlier address.
        if (count >= 3 and i < len(run) and good_targets == count
                and len(set(values)) == count):
            return i
    return 0


# Symbol glyphs are non-ASCII like kana, so "mostly non-ASCII" does not mean "text". Anywhere that distinction
# matters, count letters specifically.
# ・。、「」 are PUNCTUATION and must not be counted as symbols: 「ボク・・・しないよ・・・。」 is a normal line, but with
# ・ in the symbol set it looked like 54% artwork and got thrown away.
SYMBOLS = set("○✕↑↓→←≡▼♪♥")
PUNCT = set("・。、「」")
NON_LETTER = SYMBOLS | PUNCT


def letter_count(run):
    """How many glyphs in `run` are actual letters or kanji (kana, kanji), ignoring symbols and punctuation."""
    n = 0
    for b in run:
        ch = CMAP.get(b, "")
        if ch and ord(ch[0]) > 0x7E and ch[0] not in NON_LETTER:
            n += 1
    return n


def _starts_a_string(data, target):
    """True when `target` begins a 0x00-terminated run that reads as text.

    The letter requirement is what keeps a katakana job name from looking like a pointer table: ▼アクアメイジ is
    23 74 7B 74 95 75 ED, whose byte pairs all fall in the pointer window and resolve inside the bank, so once the
    symbol codes were mapped a shape+density test started eating real names again.
    """
    if not 0x4000 <= target < len(data):
        return False
    if data[target] == 0x00:
        return False
    end = data.find(b"\x00", target)
    if end < 0 or end == target:
        return False
    body = data[target:end]
    return letter_count(body) >= 2 and plausible_text(body, min_jp=0.4)


def is_pointer_record(addr, run):
    """True when a 0x00-terminated run is really a 24-bit pointer record, not text.

    Some banks hold pointer tables written as 4 bytes: `LO HI BANK 00`. The trailing 0x00 makes the extractor see a
    3-byte "string", and because the pointer bytes fall in the kana range the text filter accepts them - so a
    translation would overwrite a pointer table. Bank 71's table at 0x11C025 is the case that exposed this.

    The test is exact, not heuristic:
      * the run is exactly 3 bytes,
      * its third byte equals the bank that contains the record (the pointer's bank component),
      * its low 16 bits are a 0x4000-window address (0x4000-0x7FFF), which is how a banked pointer is written.
    """
    if len(run) != 3:
        return False
    bank = addr // 0x4000
    if run[2] != bank:
        return False
    return 0x4000 <= (run[1] << 8 | run[0]) <= 0x7FFF


def plausible_text(run, min_jp=0.5, min_known=0.98):
    """Is this 0x00-terminated run a real message, or machine code / artwork that happens to decode?

    Signals:
      * almost every byte must be a known glyph or a 2-byte control (`min_known`, default 0.98). This is the signal
        that actually separates text from code: real dialogue is fully mapped, while Z80 instructions leave stray
        unmapped opcodes behind. Ten instructions at bank 3's 0xC089-0xC175 were exported to a translator as dialogue
        because an earlier filter only required half the bytes to be known.
      * at least half the bytes must be in the table at all (else it is binary),
      * at least `min_jp` of them must draw a non-ASCII character (Japanese, not ASCII art).

    Everything cleverer than this was measured and rejected, because each rule threw away real lines:
      * "3+ consecutive ASCII letters is noise" dropped "Aボタンをおしてください" and "EVER GREEN",
      * "a repeated byte motif is compressed data" dropped "へへへ" and the "・・・・" ellipsis, and with them the
        already-translated 0x9C0A0 and 0x9C864,
      * "two graphical marks means artwork" dropped 0x9C864, where ▼ is a legitimate item placeholder used twice.

    The separate hazard of overwriting a pointer table is covered exactly by `is_pointer_record`.
    """
    if len(run) < 2:
        return False
    known = sum(1 for b in run if b in CMAP or b in CONTROL)
    if known < len(run) * min_known:
        return False
    jp = sum(1 for b in run if b in CMAP and bool(CMAP[b]) and ord(CMAP[b][0]) > 0x7E)
    if jp < len(run) * min_jp:
        return False
    # The graphical marks (▼ ✕ ♪ ^) are cursors, bullets and item placeholders; real lines use several of them
    # ("なにか▼を きないと"), so they are NOT treated as evidence of artwork.
    #
    # Symbol DUMPS are a different matter: bank 3 embeds a table that decodes to "&D^D4D8D=DCDI…↑D…↓E…", and a run
    # made mostly of arrows and circles is artwork, not a sentence. Real dialogue and menus use symbols sparingly.
    if len(run) >= 4:
        glyphs = sum(1 for b in run if b in CMAP)
        symbols = sum(1 for b in run if CMAP.get(b, "")[:1] in SYMBOLS and CMAP.get(b))
        if glyphs and symbols > glyphs * 0.3:
            return False
    #
    # Brackets and comparison signs are the last signal: machine code decodes to fragments like ")ダツャ>" - every byte
    # names a glyph, so no density test catches it, but real Japanese prose never opens with a closing bracket. This is
    # what rejects bank 3's 0xC175, the one instruction that survived the mapping test.
    # The test must look at the DECODED character: 0x7D draws コ, so a byte-value check here would reject every string
    # starting with コ ("コスチュームの") - the same mistake the old ASCII-letter rule made.
    first = CMAP.get(run[0], "")
    last = CMAP.get(run[-1], "")
    # The `first and` guard matters: an unmapped or control byte yields "", and `"" in ")]}>"` is True in Python, which
    # silently rejected every string that begins with a control code (<04DB>って…).
    if (first and first in ")]}>") or (last and last in "([{<"):
        return False
    return True


def decode(data, start=0, limit=None):
    out = []
    end = len(data) if limit is None else start + limit
    i = start
    while i < end:
        b = data[i]
        if b == 0x00:
            break
        if b in CONTROL_WIDTH:
            width = CONTROL_WIDTH[b]
            # A control truncated by the end of the run is NOT a control: there are not enough bytes for its
            # parameters. Emitting it as <05> (a single byte) keeps the roundtrip exact; padding it with zeroes would
            # invent bytes the ROM does not contain (0x11BDC ends in a lone 0x05).
            if i + width <= end:
                seq = data[i:i + width]
                out.append("<" + seq.hex().upper() + ">")
                i += width
                continue
            out.append(f"<{b:02X}>")
            i += 1
            continue
            continue
        out.append(CMAP.get(b, f"<{b:02X}>"))
        i += 1
    return "".join(out)


def strings(data, lo, hi, minlen=3):
    out, start = [], None
    for i in range(lo, hi):
        b = data[i]
        if b == 0x00:
            if start is not None and i - start >= minlen:
                run = data[start:i]
                jp = sum(1 for x in run if 0xB1 <= x <= 0xDD or x in EXTRA)
                if jp >= len(run) * 0.5:
                    out.append((start, decode(data, start, i - start)))
            start = None
        elif start is None:
            start = i
    return out


CHECKS = (
    (0x0B432, "もうありません"), (0x0B448, "ここで はつかえません"), (0x0B49B, "すてますか?"),
    (0x0B4AA, "いれますか?"), (0x0B4EB, "あまりあわない"), (0x0B4F3, "ふつう"), (0x0B4F7, "よくあう"),
    (0x0B596, "なりました"), (0x0B5BD, "おわりますか?"), (0x0B53F, "てきからみえなくなった"),
)


def selftest(data):
    bad = []
    for addr, want in CHECKS:
        got = decode(data, addr, 40)
        if not got.startswith(want.replace(" ", "")):
            bad.append((addr, want, got))
    return bad


def main():
    rom = Path(__file__).resolve().parents[2] / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
    data = rom.read_bytes()

    print("=== self-test against ROM strings the game draws")
    bad = selftest(data)
    for addr, want, got in bad:
        print(f"  MISMATCH {addr:#07X}: want {want!r} got {got!r}")
    print(f"  {len(CHECKS) - len(bad)}/{len(CHECKS)} OK")

    print("\n=== menu strings")
    for addr, text in strings(data, 0x0B400, 0x0B800)[:22]:
        print(f"  {addr:#07X}: {text}")

    print("\n=== dialogue sample (bank 39)")
    for addr, text in strings(data, 0x9C000, 0x9C600)[:10]:
        print(f"  {addr:#07X}: {text}")


if __name__ == "__main__":
    main()
