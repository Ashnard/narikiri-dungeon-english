"""Audit known translation entries without changing legacy extraction boundaries."""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import insert
from dialogue_stream import tokens, token_width


def main():
    # Independent expectations from the branch targets at 13CD..1452.
    for raw, expected in (("03d9", 2), ("04a505", 3), ("05c032", 3),
                          ("05c89400", 4), ("05d0010203", 5),
                          ("05da", 2), ("06e800", 3)):
        assert token_width(bytes.fromhex(raw), 0) == expected
    assert list(tokens(bytes.fromhex("05c894004100"), 0)) == [
        (0, bytes.fromhex("05c89400")), (4, b"A"), (5, b"\0")]
    source = insert.ROM.read_bytes()
    built = (ROOT / "build" / "topnd_en_vwf.gbc").read_bytes()
    # Restored item selectors must remain at their original byte addresses.
    # Checking the VWF output also catches compaction moving the zero operand.
    for address, expected in ((0x06449D, "05c80004"), (0x0847D7, "05c8a800"),
                              (0x0847E5, "05c06e"), (0x0847F2, "05c88b00"),
                              (0x08F5DE, "05c89400")):
        raw = bytes.fromhex(expected)
        assert source[address:address + len(raw)] == raw, f"source {address:06X}"
        assert built[address:address + len(raw)] == raw, f"built {address:06X}"
    rows = insert.load_translations()
    by_address = {row[2]: row[4] for row in rows}
    findings, failures = [], []
    for _name, _line, address, _jp, english in rows:
        try:
            stream = list(tokens(source, address))
        except ValueError as exc:
            failures.append({"address": f"{address:06X}", "reason": str(exc)})
            continue
        legacy_end = source.index(0, address)
        if stream[-1][0] == legacy_end:
            continue
        embedded = [(pos, raw) for pos, raw in stream if len(raw) > 1 and 0 in raw[1:]]
        for pos, raw in embedded:
            assert built[pos:pos + len(raw)] == raw, (
                f"embedded operand moved/corrupted at {pos:06X} in row {address:06X}: "
                f"expected {raw.hex()}, got {built[pos:pos + len(raw)].hex()}")
        findings.append({
            "address": f"{address:06X}", "english": english,
            "legacy_end": f"{legacy_end:06X}", "logical_end": f"{stream[-1][0]:06X}",
            "controls": [{"address": f"{pos:06X}", "bytes": raw.hex(" ")}
                         for pos, raw in embedded],
            "continuation_translation": by_address.get(legacy_end + 1),
            "source_bytes": source[address:stream[-1][0] + 1].hex(" "),
            "built_bytes": built[address:stream[-1][0] + 1].hex(" "),
        })
    report = {"rows": len(rows), "cross_zero_candidates": len(findings),
              "unverified_entries": len(failures), "findings": findings, "failures": failures}
    out = ROOT / "work" / "vwf" / "dialogue_boundary_audit.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "cross_zero_candidates": len(findings),
                      "unverified_entries": len(failures),
                      "operand_forms": dict(collections.Counter(
                          item["bytes"] for row in findings for item in row["controls"]))}, indent=2))


if __name__ == "__main__":
    main()
