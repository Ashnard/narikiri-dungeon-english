"""wram_textbuf.py: look for the page's characters buffered in WRAM.

If the text engine keeps the current page in RAM (which a line-rebuilding VWF renderer would need to read), the encoded
English must appear there as a run of printable bytes. This dumps WRAM while a message is on screen and prints every
run of >= 6 bytes that decodes as text through the solved table, so the buffer is either found outright or ruled out.

    python -X utf8 tools/research/wram_textbuf.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "research"))

import charmap_solved as cs  # noqa: E402
import nd  # noqa: E402

STATES = nd.ROOT / "work" / "states"


def is_printable(byte):
    ch = cs.CMAP.get(byte)
    return ch is not None and (ch.isascii() and ch.isprintable() or ch in "。、・▼")


def main():
    pb = nd.new_emulator(nd.ROOT / "build" / "topnd_en.gbc")
    with open(STATES / "gameplay_en.state", "rb") as fh:
        pb.load_state(fh)
    nd.settle(pb, max_rounds=30)

    for label in ("state", "after A"):
        data = bytes(pb.memory[0xC000:0xE000])
        runs, start = [], None
        for i, byte in enumerate(data):
            ok = is_printable(byte)
            if ok and start is None:
                start = i
            elif not ok and start is not None:
                if i - start >= 6:
                    runs.append((start, bytes(data[start:i])))
                start = None
        if start is not None and len(data) - start >= 6:
            runs.append((start, bytes(data[start:])))
        print(f"--- {label}: {len(runs)} printable run(s) of >= 6 bytes")
        for off, run in runs[:14]:
            text = cs.decode(run, 0)
            print(f"   C{off + 0xC000:04X} ({len(run):2d}) {text[:60]!r}")
        nd.press(pb, "a")
        nd.settle(pb, max_rounds=30)
    pb.stop(save=False)


if __name__ == "__main__":
    main()
