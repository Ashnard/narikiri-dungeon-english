"""Review map text missed by the normal extractor. No ROM or script writes.

Run python -X utf8 tools/research/audit_map_text.py after building. The map
record scan is independent of TEXT_REGIONS. Offset matches are evidence for
review, not an instruction decoder or proof that an event can be triggered.
"""
from collections import defaultdict, Counter
from pathlib import Path
import argparse
import csv
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import charmap_solved as cs
import insert
from dialogue_stream import tokens


def maps(data):
    """Bank 7 records with adjacent event and text pointers in the story banks."""
    def pointer(i):
        return (data[i+2] - 1) * 0x4000 + int.from_bytes(data[i:i+2], "little")

    pairs = defaultdict(list)
    for i in range(0x1D151, 0x20000 - 4):
        if (data[i-4] in (0, 1) and 25 <= data[i-1] <= 42 and 25 <= data[i+2] <= 42
                and 0x40 <= data[i-2] < 0x80 and 0x40 <= data[i+1] < 0x80
                and data[i+3] <= 16 and data[i+4] < 32):
            pairs[pointer(i-3), pointer(i)].append(i)
    return pairs


def audit(source, built, translated):
    pairs = maps(source)
    print(f"{len(pairs)} distinct map script/text pairs, {sum(map(len, pairs.values()))} records")
    starts = sorted({a for pair in pairs for a in pair})

    def stop(base):
        return min([x for x in starts if x > base] + [(base // 0x4000 + 1) * 0x4000])

    for (script, base), refs in pairs.items():
        # Observed text operands are 00/01 followed by a relative little-endian
        # word. Bound the search so an unrelated bank cannot supply the match.
        matches = defaultdict(list)
        for i in range(script + 1, stop(script) - 1):
            if source[i-1] in (0, 1):
                matches[base + int.from_bytes(source[i:i+2], "little")].append(i)
        for a in sorted(set(matches) | {base}):
            if a >= stop(base) or a in translated or (a != base and source[a-1]):
                continue
            try:
                parts = list(tokens(source, a))
            except ValueError:
                continue
            end = parts[-1][0] + 1
            if end > stop(base) or source[a:end] != built[a:end]:
                continue
            text = "".join(cs.decode(v) if len(v) == 1 else "<" + v.hex().upper() + ">"
                           for _, v in parts[:-1])
            if not re.search("[ぁ-んァ-ヶ一-龯]", text):
                continue
            if not cs.in_text_region(source.rfind(b"\0", 0, a) + 1):
                reason = "outside run bounds"
            elif not cs.plausible_text(source[a:end-1]):
                reason = "text filter"
            elif cs.needs_prose(a) and not cs.is_prose(source[a:end-1]):
                reason = "prose filter"
            else:
                reason = "review"
            ref = refs[0] if a == base else matches[a][0]
            yield (f"{a:06X}", a // 0x4000, end-a, f"{base:06X}", f"{script:06X}",
                   "map" if a == base else "relative", f"{ref:06X}", reason, text)


def verified_starts(source, *, check_size=True):
    """Pinned map references survive changes to the extractor and its filters."""
    pairs = maps(source)
    with (ROOT / "tests/map_messages.tsv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            address, base, script, ref = (int(row[k], 16) for k in ("address", "base", "script", "reference_at"))
            if (script, base) not in pairs:
                raise ValueError(f"Missing map pair for {address:06X}")
            if row["reference"] == "map":
                valid = ref in pairs[script, base] and address == base
            else:
                valid = source[ref-1] in (0, 1) and base + int.from_bytes(source[ref:ref+2], "little") == address
            if not valid or (check_size and list(tokens(source, address))[-1][0] + 1 - address != int(row["bytes"])):
                raise ValueError(f"Map message reference or size changed at {address:06X}")
            yield address


def preview(rows):
    """Exercise only the text dispatcher. The saved prologue background is unrelated."""
    import nd
    from PIL import Image, ImageDraw

    out = ROOT / "work/qa/map_text"
    out.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (4 * 168, ((len(rows)+3)//4)*64), "#e5e9ef")
    draw = ImageDraw.Draw(sheet)
    pb = nd.new_emulator(ROOT / "build/topnd_en_vwf.gbc")
    try:
        for index, row in enumerate(rows):
            with (ROOT / "work/vwf/control_prefix_entry.state").open("rb") as checkpoint:
                pb.load_state(checkpoint)
            a = int(row[0], 16)
            pb.memory[0xC706:0xC709] = [a // 16384, a % 256, 64 + (a // 256) % 64]
            pb.register_file.PC = 0x4086
            # Short banners can fade out before the longer messages finish.
            frames = []
            for _ in range(8):
                pb.tick(5, True)
                frames.append(pb.screen.image.copy())
            image = max(frames, key=lambda f: f.crop((8, 112, 152, 136)).convert("L").histogram()[0])
            image.save(out / (row[0] + ".png"))
            x, y = index % 4 * 168 + 4, index // 4 * 64
            draw.text((x, y), row[0], fill="#102030")
            sheet.paste(image.crop((0, 104, 160, 144)), (x, y+16))
    finally:
        pb.stop(save=False)
    sheet.save(out / "dispatch.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screens", action="store_true", help="preview first pages in PyBoy")
    args = parser.parse_args()
    original = insert.ROM.read_bytes()
    current = (ROOT / "build/topnd_en_vwf.gbc").read_bytes()
    rows = list(audit(original, current, {r[2] for r in insert.load_translations()}))
    dest = ROOT / "work/map_text_review.tsv"
    with dest.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("address", "bank", "bytes", "base", "script", "reference",
                         "reference_at", "filter", "source"))
        writer.writerows(rows)
    print(f"{len(rows)} candidates by bank", dict(Counter(row[1] for row in rows)))
    print(Counter(row[-2] for row in rows), dest)
    if args.screens and rows:
        preview(rows)
