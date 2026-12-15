"""Reproduce the full-build VWF native-fallback classification.

Run after ``tools/build.py`` and ``tools/make_font_vwf.py`` (or after
``tools/build_vwf.py``):

    python -X utf8 tools/research/audit_vwf_fallbacks.py

The JSON report is written under ``work/vwf`` and includes every rejected page,
its source address, text, and first eligibility/width reason.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import insert as text_insert  # noqa: E402
import vwf_rom_harness as harness  # noqa: E402


def main() -> int:
    source = (ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc").read_bytes()
    image = bytearray((ROOT / "build" / "topnd_en.gbc").read_bytes())
    meta = json.loads((harness.OUT / "font.json").read_text(encoding="utf-8"))
    charset = meta["charset"]
    widths_blob = (harness.OUT / "widths.bin").read_bytes()
    widths = {char: widths_blob[i] for i, char in enumerate(charset)}
    glyph_for_code = harness.glyph_for_encoded_code()
    dynamic_strings = harness.dynamic_label_strings(image, glyph_for_code, widths)
    _markers, production = harness.prepare_full_translation(bytearray(image), source)
    logical_rows = {int(address, 16) for address in production["logical_stream_rows"]}
    reasons: collections.Counter[str] = collections.Counter()
    rejected: list[dict[str, object]] = []
    row_overflows: list[str] = []

    for name, line, address, _japanese, english in text_insert.load_translations():
        if address in harness.VWF_FIXED_UI_ROWS:
            continue
        if address in logical_rows:
            continue  # Production validates these as complete, address-stable streams.
        if address % 0x4000 == 0:
            if text_insert.encode(english)[0] != address // 0x4000:
                raise ValueError(f"missing bank ID at {address:06X}")
            address += 1
            english = harness.without_bank_id(english)
        original = text_insert.encode(english)
        end = source.find(b"\0", address)
        if address >= len(source) or end < 0:
            continue
        slot = end - address
        if (image[address:address + len(original)] != original or
                image[address + len(original)] != 0):
            continue

        emitted = bytearray()
        for page_index, page in enumerate(english.split("|")):
            compact = re.sub(r" +", " ", page.strip())
            candidate = text_insert.encode(compact)
            codes = text_insert.encode(page)
            reason: str | None = None
            safe = address not in harness.VWF_NATIVE_LAYOUT_ROWS
            if not safe:
                reason = "fixed_layout_row"

            i = 0
            while safe and i < len(codes):
                code = codes[i]
                if code == 0x03 and i + 1 < len(codes):
                    i += harness.token_width(codes, i)
                    if i > len(codes):
                        safe = False
                        reason = "truncated_parameter"
                elif code == 0x01:
                    i += 1
                elif (code == 0x05 and i + 2 < len(codes) and
                      (code << 16 | codes[i + 1] << 8 | codes[i + 2]) in harness.ZERO_WIDTH_ESCAPED_CONTROLS):
                    i += 3
                elif (code == 0x05 and i + 1 < len(codes) and
                      (code << 8 | codes[i + 1]) in harness.DYNAMIC_FIXED_CONTROLS):
                    i += 2
                elif (name_control := harness.name_control_at(codes, i)) is not None:
                    i += name_control[1]
                elif (code == 0x06 and i + 2 < len(codes) and
                      ((code << 16) | (codes[i + 1] << 8) | codes[i + 2])
                      in harness.NUMERIC_INSERT_CONTROLS):
                    i += 3
                elif (code == 0x05 and i + 2 < len(codes) and
                      ((code << 16) | (codes[i + 1] << 8) | codes[i + 2])
                      in harness.CONTEXT_DYNAMIC_CONTROLS):
                    i += 3
                elif (code == 0x05 and i + 2 < len(codes) and
                      ((code << 16) | (codes[i + 1] << 8) | codes[i + 2])
                      in dynamic_strings):
                    i += 3
                elif code < 0x20 or code not in glyph_for_code:
                    if code in (0x04, 0x05, 0x06) and i + 1 < len(codes):
                        width = {0x04: 2, 0x05: 3, 0x06: 3}[code]
                        token = codes[i:i + width]
                        reason = "control_" + "".join(f"{part:02X}" for part in token)
                    else:
                        reason = f"byte_{code:02X}"
                    safe = False
                else:
                    i += 1

            page_source = address + len(emitted)
            chunks = None
            if safe and page_source in harness.VWF_NATIVE_PAGE_STARTS:
                reason = "camera_page_start"
            elif safe:
                if harness.page_fits_vwf_context(compact, glyph_for_code, widths, dynamic_strings):
                    chunks = [candidate]
                else:
                    chunks = harness.split_page_vwf(candidate, glyph_for_code, widths,
                                                    dynamic_strings)
                    if chunks is None:
                        reason = "pixel_width_overflow"

            if chunks is not None:
                for chunk_index, chunk in enumerate(chunks):
                    if chunk_index:
                        emitted.append(0x02)
                    emitted.extend(chunk)
            else:
                if reason is None:
                    reason = "unsupported_control_or_symbol"
                reasons[reason] += 1
                rejected.append({
                    "address": f"{page_source:06X}",
                    "row_address": f"{address:06X}",
                    "source": name,
                    "line": line,
                    "reason": reason,
                    "page": page,
                })
                emitted.extend(text_insert.encode(page))

            if page_index < len(english.split("|")) - 1:
                emitted.append(0x02)

        if len(emitted) > slot:
            row_overflows.append(f"{address:06X}")

    report = {
        "production_unsafe_pages": production["native_pages_unsafe"],
        "production_overflow_pages": production["native_pages_overflow"],
        "fallback_pages": len(rejected),
        "reason_counts": dict(reasons.most_common()),
        "row_overflows": row_overflows,
        "pages": rejected,
    }
    output = harness.OUT / "native_fallback_audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"fallback_pages={len(rejected)} row_overflows={len(row_overflows)}")
    for reason, count in reasons.most_common():
        print(f"{count:3} {reason}")
    print(f"report: {output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
