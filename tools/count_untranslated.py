"""count_untranslated.py: how many text strings inside the known text regions were never extracted?

`scan_still_japanese.py` flags any code byte that decodes as kana, which drowns the answer in graphics noise. This walks
the same ground but only accepts strings that *start inside `charmap_solved.TEXT_REGIONS`* - where the dialogue engine
draws from - and are *not in the corpus*, i.e. genuinely missed by the extractor. That set is the work list the RC1
play-test ran into.

    python -X utf8 tools/count_untranslated.py [--limit 30]
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools' / 'research'))

import charmap_solved as cs  # noqa: E402
import insert as ins  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=25)
    ap.add_argument('--min-len', type=int, default=6)
    args = ap.parse_args()

    dump = ins.ROM.read_bytes()
    build = (ROOT / 'build' / 'topnd_en.gbc').read_bytes()
    rows = {addr for _n, _l, addr, _s, _e in ins.load_translations()}

    missed = []
    for addr in range(len(dump)):
        bank = addr // 0x4000
        if bank not in cs.TEXT_BANKS or not cs.in_text_region(addr):
            continue
        if addr in rows:
            continue
        if addr > 0 and dump[addr - 1] != 0x00:
            continue                      # only string starts
        end = dump.find(b'\x00', addr)
        if end < 0 or end - addr < args.min_len:
            continue
        text = cs.decode(dump[addr:end], 0)
        letters = [ch for ch in text if ch not in cs.CONTROL]
        if not letters:
            continue
        kana = sum(1 for ch in letters if '\u3040' <= ch <= '\u30ff' or '\u4e00' <= ch <= '\u9fff')
        if kana / len(letters) < 0.7:
            continue
        if dump[addr:end] != build[addr:end]:
            continue                      # already replaced by something
        missed.append((addr, len(letters), text))

    print(f'strings inside a text region, not in the corpus, still Japanese: {len(missed)}')
    per_bank = Counter(a // 0x4000 for a, _n, _t in missed)
    print('by bank:', dict(sorted(per_bank.items())))
    print()
    for addr, n, text in missed[:args.limit]:
        print(f'  {addr:#08X} bank {addr // 0x4000:3d} {n:3d} chars  {text[:64]!r}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
