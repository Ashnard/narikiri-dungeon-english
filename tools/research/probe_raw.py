"""probe_raw.py: write raw hex bytes into a dialogue string and screenshot, to identify punctuation codes.

The inserter's character map only covers verified characters. This is the escape hatch used while establishing the
map: give it hex bytes and it patches them in, so every candidate punctuation code can be judged by eye in the real
text box.

    python -X utf8 probe_raw.py --addr 0xA1BCC --hex "41 42 2C 43 44 2E 45 46" --presses 8 --out work/qa/p.png
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import nd  # noqa: E402,i
from insert_helpers import fix_checksum  # noqa: E402

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--addr", required=True)
    ap.add_argument("--hex", required=True)
    ap.add_argument("--presses", type=int, default=8)
    ap.add_argument("--out", default="work/qa/raw.png")
    args = ap.parse_args()

    addr = int(args.addr, 16)
    payload = bytes(int(b, 16) for b in args.hex.replace(",", " ").split())
    data = ROM.read_bytes()
    end = data.find(b"\x00", addr)
    slot = end - addr
    if len(payload) > slot:
        raise SystemExit(f"payload {len(payload)} > slot {slot}")
    buf = bytearray(data)
    buf[addr:addr + len(payload)] = payload
    buf[addr + len(payload)] = 0x00
    fix_checksum(buf)
    probe = ROOT / "build" / "probe.gbc"
    probe.parent.mkdir(exist_ok=True)
    probe.write_bytes(bytes(buf))
    print(f"slot {slot}, wrote {len(payload)} bytes to {addr:#07X}")

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-X", "utf8", str(HERE / "verify_screen.py"),
                    "--rom", str(probe), "--presses", str(args.presses), "--out", str(out)], check=True)


if __name__ == "__main__":
    main()
