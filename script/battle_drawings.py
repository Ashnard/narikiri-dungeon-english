"""The words that pop up over the party after a battle (D62). tools/battle_words.py puts them into the main build.

Each picture is 24x16 pixels, two rows of six-pixel capitals. The tool adds the black outline, so letters need one empty pixel
to their neighbours and to the edges of the picture.
"""

# first tile in the sheet -> (what the Japanese said, (upper word, x), (lower word, x))
WORDS = {
    38: ("レベルアップ!", ("LEVEL", 2), ("UP!", 5)),
    44: ("ニュースキル!", ("NEW", 5), ("SKILL!", 1)),
    50: ("クラスマスター!", ("CLASS", 2), ("MASTER", 1)),
}

GLYPHS = {
    "A": "###|#.#|#.#|###|#.#|#.#",
    "C": "###|#..|#..|#..|#..|###",
    "E": "##|#.|##|#.|#.|##",
    "I": "#|#|#|#|#|#",
    "K": "#.#|#.#|##.|##.|#.#|#.#",
    "L": "#..|#..|#..|#..|#..|###",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#",
    "N": "#..#|##.#|##.#|#.##|#.##|#..#",
    "P": "####|#..#|#..#|####|#...|#...",
    "R": "##.|#.#|#.#|##.|#.#|#.#",
    "S": "###|#..|###|..#|..#|###",
    "T": "###|.#.|.#.|.#.|.#.|.#.",
    "U": "#..#|#..#|#..#|#..#|#..#|####",
    "V": "#.#|#.#|#.#|#.#|#.#|.#.",
    "W": "#...#|#...#|#.#.#|#.#.#|##.##|#...#",
    "!": "#|#|#|#|.|#",
}
# Letters that are drawn in another shape in one word, where there is more or less room.
VARIANTS = {
    ("LEVEL", "E"): "###|#..|##.|#..|#..|###",
    ("MASTER", "M"): "#.#|###|###|#.#|#.#|#.#",
}
