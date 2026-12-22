"""font_mock.py: compare dialogue and menu fonts on real game screens, and measure how much text each one holds.

Nothing here touches a ROM. It draws candidate fonts over the screenshots in docs/screenshots/rc1/, cutting every glyph to
the 8 px row the engine has, and wraps the released dialogue with each font.

    python -X utf8 tools/research/font_mock.py      # work/fonts/dialogue.png, menus.png, and the numbers
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT.parent / "fonts"
SHOTS = ROOT / "docs" / "screenshots" / "rc1"
OUT = ROOT / "work" / "fonts"
sys.path[:0] = [str(ROOT / "script"), str(ROOT / "tools")]

FACES = {
    "Pixuf": ("Pixuf.ttf", 8),
    "m3x6": ("m3x6.ttf", 16),
    "Blocky Pixel": ("BlockyPixel.ttf", 12),
    "Undead Pixel 8": ("UndeadPixelLight8/Undead Pixel 8.ttf", 8),
    "Micro Pixel": ("MicroPixel.ttf", 9),
    "Chunky Sans 8": ("NotJamChunkySans8/NotJamChunky8.ttf", 8),
    "Mono Clean 8": ("NotJamMonoClean8/Not Jam Mono Clean 8.ttf", 8),
}
CHARS = "".join(map(chr, range(0x20, 0x7F)))
NAMES = "MEL DIO KLUE CLESS MINT CHESTER ARCHE KLARTH SUZU DHAOS NORN GALD EXP CP HP TP".split()


class Face:
    def __init__(self, name):
        path, size = FACES[name]
        self.font = ImageFont.truetype(str(FONTS / path), size)
        self.name, self.glyphs, self.clipped = name, {}, []
        tall = Image.new("1", (24, 40))
        top = self.bounds("H")
        low = max(self.bounds(c)[3] for c in "gjpqy")
        self.descent = low - top[3]
        base = 8 - self.descent if top[3] - top[1] + self.descent <= 8 else 7
        base = min(base, 7)
        for ch in CHARS:
            img = tall.copy()
            ImageDraw.Draw(img).text((4, 10), ch, font=self.font, fill=1)
            shift = base - top[3]
            cell = Image.new("1", (16, 8))
            cell.paste(img.crop((4, -shift, 20, 8 - shift)))
            ink = img.getbbox()
            if ink and (ink[1] + shift < 0 or ink[3] + shift > 8):
                self.clipped.append(ch)
            self.glyphs[ch] = (cell, max(1, round(self.font.getlength(ch))))

    def bounds(self, ch):
        img = Image.new("1", (24, 40))
        ImageDraw.Draw(img).text((4, 10), ch, font=self.font, fill=1)
        return img.getbbox()

    def width(self, text):
        return sum(self.glyphs.get(c, self.glyphs["?"])[1] for c in text)

    def draw(self, img, x, y, text):
        for ch in text:
            cell, advance = self.glyphs.get(ch, self.glyphs["?"])
            img.paste((0, 0, 0), (x, y), cell)
            x += advance
        return x


def sentence_case(text):
    """Rough mixed case for measuring only; the real script would need a reviewed pass."""
    text = re.sub(r"(^|[.!?]\s+|\n)([a-z])", lambda m: m[1] + m[2].upper(), text.lower())
    text = re.sub(r"\bi\b", "I", text)
    for name in NAMES:
        text = re.sub(rf"\b{name.lower()}\b", name if len(name) < 3 or name == "EXP" else name.capitalize(), text)
    return text


def wrap(face, text, limits=(128, 120)):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and face.width(trial) > limits[len(lines) % 2]:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def shot(name):
    im = Image.open(SHOTS / name).convert("RGB")
    return im.resize((160, 144), Image.NEAREST)


def clear(img, x, y, w, h=8):
    img.paste((248, 248, 248), (x, y, x + w, y + h))


def sheet(images, columns, path, zoom=3):
    label = ImageFont.load_default(14)
    w, h = images[0][1].width * zoom, images[0][1].height * zoom
    rows = -(-len(images) // columns)
    out = Image.new("RGB", (columns * (w + 12), rows * (h + 30)), (40, 40, 40))
    for i, (title, im) in enumerate(images):
        x, y = (i % columns) * (w + 12) + 6, (i // columns) * (h + 30)
        ImageDraw.Draw(out).text((x, y + 6), title, font=label, fill=(255, 255, 255))
        out.paste(im.resize((w, h), Image.NEAREST), (x, y + 26))
    out.save(path)


def corpus():
    from vwf_expanded_text import ENTRIES
    from vwf_review_text import REVIEW_ENTRIES
    table = {}
    for name in ("translations.txt", "manual.txt"):
        for line in (ROOT / "script" / name).read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#") and "\t" in line:
                addr, text = line.split("\t", 1)
                table[int(addr, 16)] = text
    table.update(ENTRIES)
    table.update(REVIEW_ENTRIES)
    rows = [v if isinstance(v, str) else " ".join(v) for v in table.values()]
    clean = [re.sub(r"\{[0-9A-Fa-f]+\}", "", r).replace("|", " ").replace("~", " ") for r in rows]
    return [" ".join(r.split()) for r in clean if len(r.split()) > 4]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    faces = {n: Face(n) for n in FACES}
    try:
        rows = corpus()
    except (ImportError, AttributeError) as exc:
        raise SystemExit(f"cannot read the dialogue: {exc}")
    print(f"{len(rows)} dialogue lines")
    base = None
    for n in ("Pixuf", "m3x6", "Blocky Pixel", "Undead Pixel 8", "Micro Pixel", "Chunky Sans 8"):
        for case, fn in (("CAPS", str), ("Mixed", sentence_case)):
            texts = [fn(r) for r in rows]
            chars = sum(map(len, texts))
            advance = sum(faces[n].width(t) for t in texts) / chars
            pages = sum(-(-len(wrap(faces[n], t)) // 2) for t in texts)
            base = base or pages
            print(f"{n:15} {case:5}  {advance:4.2f} px a letter  {128 / advance:4.1f} letters a line  "
                  f"{pages} pages ({100 * (pages - base) / base:+.0f}%)")
        print(f"{'':15} clipped by the 8 px row: {''.join(faces[n].clipped) or 'nothing'}")

    text = "I was so young, I gave up quickly... Maybe you should journey on, Mel!"
    images = []
    for n, caps in (("Pixuf", True), ("Pixuf", False), ("m3x6", False), ("Blocky Pixel", False),
                    ("Undead Pixel 8", False), ("Chunky Sans 8", False)):
        im = shot("03_story_vwf.png")
        clear(im, 14, 112, 130, 24)
        for i, line in enumerate(wrap(faces[n], text.upper() if caps else text)[:2]):
            faces[n].draw(im, 16, 112 + 16 * i, line)
        images.append((f"{n} - {'capitals (now)' if caps else 'upper and lower case'}", im))
    sheet(images, 3, OUT / "dialogue.png")

    images = [("Costume list - now", shot("09_costume_list.png")), ("Equipment - now", shot("15_accessory_stats.png")),
              ("Pause menu - now", shot("08_pause_menu.png"))]
    for n in ("Pixuf", "Blocky Pixel", "m3x6"):
        f = faces[n]
        im = shot("09_costume_list.png")
        for y, name in ((49, "Swordsman"), (65, "Pharmacist"), (81, "Treasure Hunter")):
            clear(im, 16, y, 64)
            f.draw(im, 16, y, name)
        images.append((f"{n} - packed into the same 8 tiles", im))
        im = shot("15_accessory_stats.png")
        for y, name in ((33, "STR Earring F"), (49, "DEF Ring F")):
            clear(im, 16, y, 65)
            f.draw(im, 16, y, name)
        clear(im, 8, 113, 80)
        f.draw(im, 8, 113, "Strength Earring F")
        clear(im, 8, 129, 144)
        f.draw(im, 8, 129, "Makes you a little stronger.")
        images.append((f"{n} - full names and help", im))
        im = shot("08_pause_menu.png")
        for y, name in zip(range(9, 121, 16), ("Skills", "Equipment", "Items", "Formation", "Tactics", "Status", "Suspend")):
            clear(im, 16, y, 40)
            f.draw(im, 16, y, name)
        images.append((f"{n} - same 5 tiles per label", im))
    sheet(images, 3, OUT / "menus.png", 2)
    print("label widths in px (5 tiles = 40, 8 tiles = 64):")
    for name in ("Equipment", "Formation", "Swordsman", "Treasure Hunter", "Strength Earring F"):
        print(f"  {name:19}", "  ".join(f"{n} {faces[n].width(name)}" for n in ("Pixuf", "Blocky Pixel", "m3x6")))


if __name__ == "__main__":
    main()
