"""Find Japanese strings reached by same-bank pointer runs across the entire ROM.

This reports candidates, not confirmed untranslated dialogue. Requiring several
string targets reduces code/graphics noise without relying on TEXT_BANKS.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]
import insert
import charmap_solved as cs


def japanese_string(image, address, bank_end):
    end = image.find(b"\0", address, min(address + 96, bank_end))
    if end < 0 or end - address < 3:
        return None
    raw = image[address:end]
    if any(code < 7 or code not in cs.CMAP for code in raw):
        return None
    text = cs.decode(raw)
    japanese = sum("\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff" for ch in text)
    if japanese < 3 or japanese < len(text) / 2:
        return None
    return text


def main():
    source = insert.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    groups = []
    def finish(run, bank):
        if len(run) < 4 or len({row["original_target"] for row in run}) < 3:
            return
        targets = [int(row["original_target"], 16) for row in run]
        adjacent = sum(source.index(0, left) + 1 == right for left, right in zip(targets, targets[1:]))
        # Preserve sparse candidates too, but rank compact string tables above
        # accidental runs stepping across graphics or into string interiors.
        groups.append({"bank": bank, "table": run[0]["pointer_at"],
                       "adjacent_string_pairs": adjacent,
                       "review_priority": "compact_table" if adjacent >= 3 else "unclassified",
                       "entries": run})
    for bank in range(1, len(source) // 0x4000):
        start, end = bank * 0x4000, (bank + 1) * 0x4000
        for parity in (0, 1):
            run = []
            for at in range(start + parity, end - 1, 2):
                ptr = int.from_bytes(source[at:at + 2], "little")
                target = start + ptr - 0x4000
                text = japanese_string(source, target, end) if 0x4000 <= ptr < 0x8000 else None
                if text:
                    new_ptr = int.from_bytes(built[at:at + 2], "little")
                    new_target = start + new_ptr - 0x4000
                    remaining = japanese_string(built, new_target, end) if 0x4000 <= new_ptr < 0x8000 else None
                    run.append({"pointer_at": f"{at:06X}", "original_target": f"{target:06X}",
                                "japanese": text, "current_target": f"{new_target:06X}",
                                "remaining_japanese": remaining})
                    continue
                finish(run, bank)
                run = []
            finish(run, bank)
    report = {"groups": groups, "remaining_candidates": sum(
        bool(row["remaining_japanese"]) for group in groups for row in group["entries"])}
    out = ROOT / "work" / "vwf" / "pointer_text_audit.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(groups)} pointer-run candidates; {report['remaining_candidates']} Japanese target candidates remain")
    priority = sorted(groups, key=lambda group: -group["adjacent_string_pairs"])
    for group in priority:
        remaining = [row for row in group["entries"] if row["remaining_japanese"]]
        if remaining and group["review_priority"] == "compact_table":
            print(group["table"], len(remaining), repr(remaining[0]["remaining_japanese"]))


if __name__ == "__main__":
    main()
