"""Allocate and redirect selected VWF dialogue into a dedicated ROM bank."""
import json
from collections import Counter
from pathlib import Path

import dialogue_case
import insert
import vwf_rom_harness as h
from dialogue_stream import tokens

ROOT = Path(__file__).resolve().parents[1]
BANK = h.EXPANDED_DIALOGUE_BANK          # 0x91: payload text
# The redirect table used to live in bank 5 (0x7D90..0x7F80, 99 slots), which
# capped the expanded set at 99 lines. It now lives in a free extension bank,
# together with the lookup helper, so the only remaining limit is that bank's
# size: 0x4200..0x8000 holds 2645 six-byte records and a terminator.
#
# The helper cannot live in bank 5 any more: it has to read the table from the
# extension bank, and mapping a bank swaps out 0x4000-0x7FFF, where bank 5 code
# runs. Instead bank 5 keeps a 9-byte stub at 0x7D90 that far-calls the helper
# with the game's own `CALL 0x04F7` trampoline (address + bank follows the call;
# the trampoline restores the caller bank). The helper in turn far-calls 0x163D
# to read one source byte, so that call restores *its* bank (0x92). Bank 0x92
# starts with its own id byte, as every bank in this ROM does, so the far-call
# frame restores it.
#
# One bank's table is too small for the whole script, so there are two banks of the same layout: the stub calls the
# first one for source banks below SECOND_TABLE_FROM and the second one for the rest.
TABLE_BANKS = (0x92, 0xAF)
SECOND_TABLE_FROM = 0x20
HELPER = 0x4001                          # after the bank-id byte at 0x4000
INDEX = 0x4180                           # address of each source bank's first record
TABLE = 0x4200
TABLE_END = 0x8000
STUB = 0x7D90                            # bank 5, inside the freed table area
FETCH_CALL = 0x14086
# Each payload bank holds its own id in its first byte, like every stock bank: an interrupt handler restores the ROM bank
# from that byte. RC2 lacked it, so an interrupt inside the stock name-control reader (bank 0, 13CD) mapped a wrong bank
# and an inserted name came out missing or wrong (D55).


def fetch_helper(source_banks):
    """Match source bank and pointer, then load the destination pointer and bank.

    This runs for every letter, so it only looks at the records of the source bank: they stand together in the table, and
    INDEX holds the address of the first one for each bank from the lowest source bank up.
    """
    first, count = min(source_banks), max(source_banks) - min(source_banks) + 1
    a = h.Asm(HELPER)
    a.emit(0xFA, 0x06, 0xC7, 0xD6, first, 0xFE, count)      # LD A,(C706); SUB first; CP count
    a.jr(0x38, "search")
    a.abs(0xC3, "fetch")
    a.label("search")
    a.emit(0xC5, 0xD5, 0xE5,
           0x6F, 0x26, 0x00, 0x29, 0x11, INDEX & 0xFF, INDEX >> 8, 0x19, 0x2A, 0x66, 0x6F,      # HL = INDEX[A]
           0xFA, 0x06, 0xC7, 0x47, 0xFA, 0x07, 0xC7, 0x4F, 0xFA, 0x08, 0xC7, 0x57)
    a.label("next")
    a.emit(0x2A, 0xB8)
    a.jr(0x20, "done")                  # another bank's record, or the terminator
    a.emit(0x2A, 0xB9)
    a.jr(0x20, "skip3")
    a.emit(0x2A, 0xBA)
    a.jr(0x20, "skip2")
    a.emit(0x2A, 0xEA, 0x07, 0xC7, 0x2A, 0xEA, 0x08, 0xC7,
           0x7E, 0xEA, 0x06, 0xC7)
    a.jr(0x18, "done")
    a.label("skip3")
    a.emit(0x23)
    a.label("skip2")
    a.emit(0x23, 0x23, 0x23)
    a.jr(0x18, "next")
    a.label("done")
    a.emit(0xE1, 0xD1, 0xC1)
    a.label("fetch")
    # 163D maps the source bank, reads one byte and restores bank 5. This
    # helper runs in a table bank, so call 163D through the stock far-call
    # trampoline: it restores the caller bank on return, which keeps the
    # RET below fetchable. Interrupts stay off (the bank-5 stub did DI) until
    # the outer trampoline has restored bank 5.
    a.emit(0xF3, 0xCD, 0xF7, 0x04, 0x3D, 0x16, 0x00, 0xC9)
    return a.resolve()


def far_call_stub():
    """Pick the table bank for the source bank, then `DI; CALL 0x04F7; helper, bank; EI; RET`: it comes back to bank 5."""
    calls = [bytes((0xF3, 0xCD, 0xF7, 0x04, HELPER & 0xFF, HELPER >> 8, bank, 0xFB, 0xC9)) for bank in TABLE_BANKS]
    # LD A,(C706); CP SECOND_TABLE_FROM; JR NC over the first call
    return bytes((0xFA, 0x06, 0xC7, 0xFE, SECOND_TABLE_FROM, 0x30, len(calls[0]))) + b"".join(calls)


def write_table(rom, bank, records):
    """The helper, the index and the records of one table bank."""
    source_banks = {record[0] for record in records}
    index = bytearray()
    for source_bank in range(min(source_banks), max(source_banks) + 1):
        index += (TABLE + 6 * sum(record[0] < source_bank for record in records)).to_bytes(2, "little")
    table = b"".join(records) + b"\0"
    helper = fetch_helper(source_banks)
    if any(rom[bank * 0x4000:(bank + 1) * 0x4000]):
        raise ValueError(f"expanded-dialogue table bank {bank:02X} is occupied")
    if HELPER + len(helper) > INDEX or INDEX + len(index) > TABLE:
        raise ValueError("expanded-dialogue helper overlaps the redirect table")
    if TABLE + len(table) > TABLE_END:
        raise ValueError(f"expanded-dialogue redirect table {bank:02X} exhausted")
    rom[bank * 0x4000] = bank            # bank id, read by the far-call frame
    for address, data in ((HELPER, helper), (INDEX, index), (TABLE, table)):
        at = bank * 0x4000 + address - 0x4000
        rom[at:at + len(data)] = data


def apply(rom, source):
    rows = {row[2]: row[4] for row in insert.load_translations()}
    entries = dialogue_case.redirected(rows)
    # A scene at the start of a bank opens after the bank's id byte, while its script row starts at the id.
    # The row at 0644A0 starts inside a control code; its text goes on at 0644A1.
    starts = set(rows) | {address + 1 for address in rows if address % 0x4000 == 0} | {0x0644A1}
    meta = json.loads((h.OUT / "font.json").read_text(encoding="utf-8"))
    widths = dict(zip(meta["charset"], (h.OUT / "widths.bin").read_bytes()))
    glyphs = h.glyph_for_encoded_code()
    dynamic = h.dynamic_label_strings(rom, glyphs, widths)
    banks = iter(h.DIALOGUE_BANKS)
    bank = next(banks)
    bank_start = bank * 0x4000
    if any(rom[bank_start:bank_start + 0x4000]):
        raise ValueError("expanded-dialogue bank is occupied")
    rom[bank_start] = bank
    offset = 1
    records = []
    report = []
    # Insertion order, not address order: existing payload offsets stay stable
    # when a line is added, so savestates captured mid-conversation (and the
    # verifiers built from them) keep addressing the same bytes.
    for address, english in entries.items():
        if address not in starts or not 0x4000 <= address < 0x200000:
            raise ValueError(f"unknown original dialogue entry {address:06X}")
        for page in english.split("|"):
            if page and not h.page_fits_vwf(page, glyphs, widths, dynamic):
                raise ValueError(f"unsupported or overflowing page at {address:06X}: {page!r}")
        payload = insert.encode_dialogue(english) + b"\0"
        source_controls = Counter(raw for _, raw in tokens(source, address) if raw[0] in (3, 4, 5, 6))
        target_stream = list(tokens(payload, 0))
        target_controls = Counter(raw for _, raw in target_stream if raw[0] in (3, 4, 5, 6))
        if source_controls != target_controls:
            raise ValueError(f"expanded dialogue changes source controls at {address:06X}: "
                             f"{source_controls!r} != {target_controls!r}")
        # dialogue_case.redirected() has already put back the waits that the short slots had lost.
        if len(target_stream) > 1 and target_stream[-2][1] == b"\x02" and not (
                dialogue_case.final_wait(source, address) or dialogue_case.final_wait(rom, address)):
            raise ValueError(f"expanded dialogue adds a final page wait at {address:06X}")
        if offset + len(payload) > 0x4000:
            bank = next(banks, None)
            if bank is None or len(payload) > 0x3FFF:
                raise ValueError("expanded-dialogue banks exhausted")
            bank_start = bank * 0x4000
            if bank_start + 0x4000 > len(rom) or any(rom[bank_start:bank_start + 0x4000]):
                raise ValueError(f"expanded-dialogue bank {bank:02X} unavailable")
            rom[bank_start] = bank
            offset = 1
        original_bank = address // 0x4000
        original_ptr = 0x4000 + address % 0x4000
        destination = 0x4000 + offset
        records.append(bytes((original_bank, original_ptr & 255, original_ptr >> 8,
                              destination & 255, destination >> 8, bank)))
        rom[bank_start + offset:bank_start + offset + len(payload)] = payload
        report.append({"source": f"{address:06X}", "destination": f"{bank:02X}:{destination:04X}",
                       "bytes": len(payload)})
        offset += len(payload)
    records.sort(key=lambda record: record[0])      # stable: within a bank they keep the order above
    stub = far_call_stub()
    stub_file = 5 * 0x4000 + (STUB - 0x4000)
    if any(rom[stub_file:stub_file + len(stub)]):
        raise ValueError("expanded-dialogue bank-5 stub overlaps existing data")
    if source[FETCH_CALL:FETCH_CALL + 3] != bytes.fromhex("CD 3D 16") or rom[FETCH_CALL:FETCH_CALL + 3] != bytes.fromhex("CD 3D 16"):
        raise ValueError("text fetch hook is occupied")
    write_table(rom, TABLE_BANKS[0], [record for record in records if record[0] < SECOND_TABLE_FROM])
    write_table(rom, TABLE_BANKS[1], [record for record in records if record[0] >= SECOND_TABLE_FROM])
    rom[stub_file:stub_file + len(stub)] = stub
    rom[FETCH_CALL:FETCH_CALL + 3] = bytes((0xCD, STUB & 255, STUB >> 8))
    return report
