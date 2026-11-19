"""Inspect completion notices truncated by the legacy NUL string boundary.

The bank-5 0x06 dispatch target is 414E -> bank-0 1386 -> 13CD.
13CD consumes the descriptor and its operand before looking for text again.
This report deliberately does not rewrite any source or ROM bytes.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADDRESSES = (0x07690F, 0x08BC42, 0x08F9C9, 0x093B75)


def main():
    rom = (ROOT / 'rom' / 'Tales of Phantasia - Narikiri Dungeon (Japan).gbc').read_bytes()
    records = []
    for address in ADDRESSES:
        legacy_end = rom.index(0, address)
        operand = rom[legacy_end - 2:legacy_end + 1]
        if operand != bytes((6, 0xE8, 0)):
            raise ValueError(f'{address:06X}: expected numeric control at legacy boundary')
        records.append({
            'address': f'{address:06X}',
            'legacy_end': f'{legacy_end:06X}',
            'control': operand.hex(' '),
            'meaning': 'signed 24-bit value at WRAM CAE3; zero is the record offset',
            'continuation_address': f'{legacy_end + 1:06X}',
            'continuation_bytes': rom[legacy_end + 1:legacy_end + 33].hex(' '),
        })
    out = ROOT / 'work' / 'vwf' / 'embedded_zero_controls.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, indent=2), encoding='utf-8')
    print(json.dumps(records, indent=2))


if __name__ == '__main__':
    main()
