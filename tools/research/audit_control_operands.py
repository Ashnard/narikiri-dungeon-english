"""Compare full dialogue operands against Japanese source; candidates need review."""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]
import insert
from dialogue_stream import tokens

# These two prose translations replace one repeated proper name with a pronoun.
# Pin the exact difference; an extra lost operand must still be reviewed.
REVIEWED = {
    0x06EF1D: (["04C007"], [], "Repeated subject becomes HE in the following sentence."),
    0x089F2E: (["04C007"], [], "Repeated subject becomes HE in the final question."),
}

def controls(data, start, end):
    return [raw.hex().upper() for at, raw in tokens(data, start)
            if at < end and len(raw) > 1 and at + len(raw) <= end]


def main():
    source = insert.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    report = json.loads((ROOT / "build" / "topnd_en_vwf.json").read_text(encoding="utf-8"))
    logical_rows = {int(at, 16) for at in report["text_processing"]["logical_stream_rows"]}
    covered_until = -1
    findings = []
    for name, _line, address, _jp, english in sorted(insert.load_translations(), key=lambda row: row[2]):
        if address in (0x014D5F,) or address % 0x4000 == 0:
            continue
        end = source.index(0, address)
        if address in logical_rows:
            if address <= covered_until:
                continue
            end = list(tokens(source, address))[-1][0]
            covered_until = end
            original = controls(source, address, end)
            translated = controls(built, address, list(tokens(built, address))[-1][0])
        else:
            original = controls(source, address, end)
            encoded = insert.encode(english)
            try:
                translated = controls(encoded + b"\0", 0, len(encoded))
            except ValueError as exc:
                findings.append({"address": f"{address:06X}", "source": name,
                                 "error": str(exc), "english": english})
                continue
        missing = list((collections.Counter(original) - collections.Counter(translated)).elements())
        added = list((collections.Counter(translated) - collections.Counter(original)).elements())
        if missing or added:
            row = {"address": f"{address:06X}", "source": name, "missing": missing,
                   "added": added, "english": english}
            if address in REVIEWED and (missing, added) == REVIEWED[address][:2]:
                row["reviewed_reason"] = REVIEWED[address][2]
            findings.append(row)
    out = ROOT / "work" / "vwf" / "control_operand_audit.json"
    out.write_text(json.dumps(findings, indent=2), encoding="utf-8")
    print(f"{len(findings)} rows with control differences or truncated operands")
    print(f"{sum('reviewed_reason' not in row for row in findings)} unreviewed differences")
    for row in findings[:25]:
        print(row["address"], row.get("missing"), row.get("added"), row.get("error", ""))


if __name__ == "__main__":
    main()
