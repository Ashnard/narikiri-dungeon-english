"""Find incomplete 04 C0 name selectors in active translations, without rewriting them."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import insert
from dialogue_stream import tokens


def main():
    source = insert.ROM.read_bytes()
    findings = []
    for name, line, address, _jp, english in insert.load_translations():
        if "{04C0}" not in english:
            continue
        controls = [raw.hex().upper() for _pos, raw in tokens(source, address)
                    if raw.startswith(b"\x04\xc0")]
        findings.append({"address": f"{address:06X}", "source": name,
                         "original_controls": controls,
                         "incomplete_tokens": english.count("{04C0}"), "english": english})
    out = ROOT / "work" / "vwf" / "name_selector_audit.json"
    out.write_text(json.dumps(findings, indent=2), encoding="utf-8")
    print(f"{len(findings)} rows contain incomplete 04C0 tokens")
    print(f"{sum(row['incomplete_tokens'] for row in findings)} incomplete token occurrences")
    print(f"{sum(len(row['original_controls']) != row['incomplete_tokens'] for row in findings)} rows need manual control-count reconciliation")


if __name__ == "__main__":
    main()
