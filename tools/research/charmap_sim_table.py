"""charmap_sim_table.py: DISPROVEN map hypothesis - kept only to show what was ruled out.

WARNING: the table this writes (`tbl/narikiri.tbl`, `tbl/charmap.json`) is WRONG. It assumes the byte -> char map
follows "existing SHIFT-JIS codes in order", which fits punctuation (、=01 。=02 ・=05) but contradicts the glyphs
read off the running game: 子=0xE3 decodes to something else entirely. Do not build on its output; the current state
of the charmap is in docs/re/text.md.

Original hypothesis, for the record:
  one byte per existing SJIS code, walked as (lead 0x81..0xFD, trail 0x40..0xFC), starting at 0x00;
  punctuation rows (0x81..) first, which is why 、=0x01, 。=0x02, ・=0x05 look right.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
data = (ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc").read_bytes()
TBL = ROOT / "tbl"
TBL.mkdir(exist_ok=True)


def decode_sjis(code):
    try:
        return bytes([code >> 8, code & 0xFF]).decode("shift_jis")
    except UnicodeDecodeError:
        return None


byte_to_char = {}
n = 0
for lead in range(0x81, 0xFE):
    if lead in (0xA0, 0xFD):
        continue
    if decode_sjis((lead << 8) | 0x40) is None:
        continue
    for trail in range(0x40, 0xFD):
        ch = decode_sjis((lead << 8) | trail)
        if ch is None:
            continue
        if n <= 0xFF:
            byte_to_char[n] = ch
        n += 1
print("total SJIS codes:", n)

# sanity: reproduce the raw bytes of 0xC24D ("・" 05 05 05) and 0xC215 (、" )。" 01 02 0D)
for ch in ("、", "。", "・", "か", "こ"):
    code = bytes(ch, "shift_jis")
    key = (code[0] << 8) | code[1]
    inv = {v: k for k, v in byte_to_char.items()}
print("anchors:", {ch: hex([k for k, v in byte_to_char.items() if v == ch][0]) for ch in ("、", "。", "・")})

CHR = dict(byte_to_char)
CHR[0x0D] = "\n"
CHR[0x00] = "\u3000"


def render(off, limit=200):
    out = []
    for i in range(limit):
        if off + i >= len(data):
            break
        c = data[off + i]
        if c in (0x0D,):
            out.append("\\n")
        elif c == 0x00:
            out.append("$")   # string terminator (verified against "ｸﾙｰﾙ"+00 at 0x6D16)
        elif c in CHR:
            out.append(CHR[c])
        else:
            out.append(f"<{c:02X}>")
    return "".join(out)


SEARCH = ["子供には", "おおきな", "あります", "かわのうせい"]


def code_bytes(ch):
    return [k for k, v in byte_to_char.items() if v == ch]


for label in SEARCH:
    pats = []
    keys = [code_bytes(c) for c in label]
    for combo in range(1):
        if all(keys):
            pats.append(bytes(k[0] for k in keys))
    for p in pats:
        hits, s = [], 0
        while True:
            o = data.find(p, s)
            if o < 0:
                break
            hits.append(o)
            s = o + 1
        print(f"{label} pattern {p.hex()}: {len(hits)} hits", [hex(h) for h in hits[:6]])
        for h in hits[:4]:
            print(f"    @{h:#07X}: {render(max(0, h - 64))!r}")

# Write the disproven table where it cannot be mistaken for a verified one.
TBL = ROOT / "work" / "charmap_hypothesis"
TBL.mkdir(parents=True, exist_ok=True)
lines = [f"{b:02X}={ch}" for b, ch in sorted(byte_to_char.items())]
lines.append("00=")
lines.append("0D=\\n")
(TBL / "DISPROVEN-narikiri.tbl").write_text("\n".join(lines) + "\n", encoding="utf-8")
(TBL / "DISPROVEN-charmap.json").write_text(json.dumps({f"{b:02X}": c for b, c in byte_to_char.items()}, ensure_ascii=False, indent=0), encoding="utf-8")
print("wrote DISPROVEN hypothesis table to", TBL, len(lines), "entries - do not use")
