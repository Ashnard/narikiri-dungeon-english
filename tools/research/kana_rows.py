"""kana_rows.py: read the kana rows of the ROM's string table directly.

The three consecutive kana rows in the ROM (hiragana at 0x9651, katakana at 0x9732, followed by the
sym/latin row) are the raw material for the byte->char map.  Printing them as raw bytes shows where each
row starts and how many entries it has, without any assumption about the index formula.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
data = (ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc").read_bytes()


def sjis(code):
    try:
        return bytes([code >> 8, code & 0xFF]).decode("shift_jis")
    except UnicodeDecodeError:
        return None


def show(start, count, label):
    print(f"== {label} @{start:#08X}  {count} bytes")
    for i in range(0, count, 16):
        chunk = data[start + i:start + i + 16]
        print(f"  +{i:04X}: " + " ".join(f"{b:02X}" for b in chunk))


show(0x9640, 0x110, "hiragana row")
show(0x9730, 0x110, "katakana row")
show(0x9830, 0x120, "next rows")

# Map the hiragana row via SJIS iota: iota 0 = ぁ (0x829F)
print("\nhiragana row decoded as SJIS iota (assuming row = ぁあぃ...):")
row = data[0x9648:0x9760]
iota = [0x829F + i for i in range(len(row))]
print("  ", "".join((sjis(c) or ".") for c in iota[:80]))
print("  first byte of row:", hex(row[0]))
