"""menu_verify.py: test code = index + 0x40 against strings known from the screen.

With あ at sheet index 0x71 and no small kana in the block, the hiragana codes are
    あ=B1 い=B2 う=B3 え=B4 お=B5 か=B6 き=B7 く=B8 け=B9 こ=BA さ=BB し=BC す=BD せ=BE そ=BF
    た=C0 ち=C1 つ=C2 て=C3 と=C4 な=C5 に=C6 ぬ=C7 ね=C8 の=C9 は=CA ひ=CB ふ=CC へ=CD ほ=CE ま=CF
So the start menu さいしょからはじめる must begin さいし = BB B2 BC.
Searching the ROM for that triple is a cheap, independent test of the mapping.
"""
from pathlib import Path

import nd


def find(data, pat, limit=12):
    hits, s = [], 0
    while len(hits) < limit:
        o = data.find(pat, s)
        if o < 0:
            break
        hits.append(o)
        s = o + 1
    return hits


def main():
    data = nd.ROM.read_bytes()
    tests = {
        "さいし (start menu)": bytes([0xBB, 0xB2, 0xBC]),
        "には (prologue)": bytes([0xC6, 0xCA]),
        "かわの (prologue)": bytes([0xB6, 0xA6, 0xC9]),
        "とくぎ (skills)": bytes([0xC4, 0xB8, 0xB7]),
        "そうび (equipment)": bytes([0xBF, 0xB3, 0xC7]),
        "どうぐ (items)": bytes([0xC3, 0xB3, 0xB8]),
        "つよさ (status)": bytes([0xC2, 0xBE, 0xBB]),
    }
    for label, pat in tests.items():
        hits = find(data, pat)
        print(f"{label:24s} {pat.hex()} -> {len(hits)} hits {[hex(h) for h in hits[:5]]}")
        for h in hits[:3]:
            ctx = data[max(0, h - 10):h + 24]
            print(f"    {h:#07X}: {ctx.hex()}")

    # The menu string seen at 0x0B62A (11 bytes) - show it with this table
    print("\nmenu-area strings decoded with あ=B1:")
    HIRA = ("あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん")
    m = {0xB1 + i: ch for i, ch in enumerate(HIRA)}
    m.update({0xA5: "、", 0xA6: "・", 0xE3: "子"})
    for start in (0x0B62A, 0x0B630, 0x0B641):
        run = data[start:start + 14]
        txt = "".join(m.get(b, f"<{b:02X}>") for b in run)
        print(f"  {start:#07X}: {txt}")


if __name__ == "__main__":
    main()
