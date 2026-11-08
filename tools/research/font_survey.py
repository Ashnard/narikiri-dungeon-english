"""font_survey.py: score every TTF in the workspace `fonts/` against the GBC text box.

The engine draws one 8x8 tile per character at an 8 px advance, so a line holds 18 characters
at most and 16 as shipped. The only quantity that changes that is the **advance** (the pen
step), which is what this measures - not the ink width, which is what `font_fit.py` used and
why its "2 per tile" branch never fired.

For each font: the pixel sizes at which it renders 1-bit crisp (a pixel font's design sizes),
the cap height there, and the mean/max advance over A-Z 0-9. A font is usable if a crisp size
gives 5-7 px caps (an 8 px tile) and a smaller advance than 9 px.

    python -X utf8 tools/research/font_survey.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT.parent / "fonts"          # workspace fonts/, next to the project
OUT = ROOT / "work" / "font_survey.json"
NEEDED = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
EXTRA = ".,!?'-:/()&%+*=<>\""
PROBE = "WHAMgjqyQ|"


def render(fnt: ImageFont.FreeTypeFont, text: str) -> Image.Image:
    w = max(8, int(fnt.getlength(text)) + 8)
    img = Image.new("L", (w, max(8, fnt.size * 2 + 4)), 0)
    ImageDraw.Draw(img).text((2, 2), text, font=fnt, fill=255)
    return img


def crisp_fraction(img: Image.Image) -> float:
    hist = img.histogram()
    return (hist[0] + hist[255]) / (sum(hist) or 1)


def ink_box(fnt: ImageFont.FreeTypeFont, ch: str) -> tuple[int, int] | None:
    bb = render(fnt, ch).getbbox()
    return (bb[2] - bb[0], bb[3] - bb[1]) if bb else None


def survey(path: Path) -> list[dict]:
    rows = []
    for size in range(4, 25):
        fnt = ImageFont.truetype(str(path), size)
        if crisp_fraction(render(fnt, PROBE)) < 0.995:
            continue
        cap = ink_box(fnt, "H")
        if not cap:
            continue
        tall = ink_box(fnt, "Hg")
        latin = [fnt.getlength(c) for c in NEEDED]
        missing = "".join(c for c in NEEDED + EXTRA if ink_box(fnt, c) is None)
        rows.append(
            {
                "size": size,
                "cap": cap[1],
                "cap_w": cap[0],
                "tall": tall[1] if tall else cap[1],
                "mono": len({round(v, 2) for v in latin}) == 1,
                "mean_adv": round(sum(latin) / len(latin), 2),
                "max_adv": round(max(latin), 1),
                "missing": missing,
            }
        )
    return rows


def main() -> None:
    out = []
    for path in sorted(FONTS.rglob("*.ttf")):
        rows = survey(path)
        if rows:
            out.append({"font": path.relative_to(FONTS).as_posix(), "sizes": rows})

    print(f"{'font':38} {'sz':>2} {'cap':>3} {'Hg':>3} {'mean':>5} {'max':>4} {'/line':>6}  missing")
    print("-" * 96)
    for entry in out:
        for s in entry["sizes"]:
            if s["size"] > 14:            # 2x and up only repeats the 1x metrics
                continue
            print(
                f"{entry['font']:38} {s['size']:>2} {s['cap']:>3} {s['tall']:>3} "
                f"{s['mean_adv']:>5} {s['max_adv']:>4} {144 // max(1, s['mean_adv']):>6}  {s['missing']}"
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"\n{len(out)} fonts measured -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
