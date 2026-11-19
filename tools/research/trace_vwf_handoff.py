"""Replay one VWF page boundary from a saved PyBoy checkpoint and trace the next glyph."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import nd
import vwf_rom_harness as harness

ROM = ROOT / "build" / "topnd_en_vwf.gbc"
STATE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "vwf" / "after_boundary29.state"
OUT = ROOT / "work" / "vwf" / ("cold_transition_trace.json" if len(sys.argv) > 1
                                else "handoff_trace.json")


def main() -> int:
    pb = nd.new_emulator(ROM)
    pb.set_emulation_speed(0)
    with STATE.open("rb") as fh:
        pb.load_state(fh)
    harness.full_dispatch_routine()
    harness.live_flush_routine()
    harness.live_glyph_routine(harness.WORD_MEASURE_ADDR, harness.PAGE_DRAWN)
    harness.marker_check_routine()

    trace = []

    def snapshot(label):
        if len(trace) >= 5000:
            return
        r = pb.register_file
        old_svbk = pb.memory[0xFF70] & 0x07
        pb.memory[0xFF70] = harness.VWF_WRAM_BANK
        active = pb.memory[harness.PAGE_ACTIVE]
        checked = pb.memory[harness.PAGE_CHECKED]
        line = pb.memory[harness.LINE]
        pen = pb.memory[harness.PEN]
        pb.memory[0xFF70] = old_svbk or 1
        trace.append({"label": label, "frame": pb.frame_count, "pc": r.PC, "sp": r.SP,
                      "af": (r.A << 8) | r.F, "bc": (r.B << 8) | r.C,
                      "de": (r.D << 8) | r.E, "hl": r.HL,
                      "state": pb.memory[0xFFD4], "source_bank": pb.memory[0xC706],
                      "source_ptr": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
                      "queue_ptr": pb.memory[0xC748] | (pb.memory[0xC749] << 8),
                      "queue_head": bytes(pb.memory[0xC748:0xC75A]).hex(),
                      "mbc_bank": pb.memory[0x2100],
                      "stack": bytes(pb.memory[r.SP:r.SP + 12]).hex(),
                      "code": pb.memory[harness.CHAR_CODE],
                      "active": active, "checked": checked,
                      "line": line, "pen": pen, "svbk": old_svbk})
        trace[-1]["code_bytes"] = bytes(pb.memory[r.PC:r.PC + 24]).hex()
        trace[-1]["data_at_de"] = pb.memory[(r.D << 8) | r.E]
        trace[-1]["bank_head"] = bytes(pb.memory[0x4000:0x4008]).hex()

    registered = set()

    def hook(bank, addr, label):
        key = (bank, addr)
        if key in registered:
            return
        registered.add(key)
        def filtered(_, name=label):
            ptr = pb.memory[0xC707] | (pb.memory[0xC708] << 8)
            if name not in ("farcall_entry", "farcall_switch", "farcall_after_switch",
                            "farcall_ret") or ptr >= 0x5B63:
                snapshot(name)
        pb.hook_register(bank, addr, filtered, None)

    for bank, addr, label in (
        (0, 0x04F7, "farcall_entry"), (0, 0x051A, "farcall_switch"),
        (0, 0x051E, "farcall_after_switch"), (0, 0x0521, "farcall_ret"),
        (0, 0x163D, "read_entry"),
        (0, 0x1649, "read_byte"),
        (0, harness.WORD_MEASURE_ADDR, "measure_entry"),
        (5, 0x4086, "decode_entry"), (5, 0x40B1, "wrap_entry"),
        (5, 0x40B8, "wrap_return"), (5, 0x40BB, "glyph_hook"),
        (5, 0x4154, "advance_source"), (5, 0x41E2, "set_state7"),
        (1, 0x4CDB, "state7"), (1, 0x4D05, "state8"),
    ):
        hook(bank, addr, label)
    for label in ("lookup", "cached_active", "unmarked", "mask_done"):
        if label in harness.MARKER_LABELS:
            addr = harness.MARKER_CHECK_ADDR + harness.MARKER_LABELS[label]
            hook(harness.FONT_BANK, addr, f"marker_{label}")
    hook(harness.FONT_BANK, harness.MARKER_CHECK_ADDR, "marker_entry")
    # Avoid hooking every bank-switch helper instruction: a single typed page
    # can call those hundreds of times and starve the renderer trace budget.
    for label in ("wrap_entry", "marker_return", "wrap_vwf", "glyph_entry",
                  "stock_glyph", "page_entry", "term_entry", "native_terminator"):
        if label in harness.DISPATCH_LABELS:
            addr = harness.DISPATCH_ADDR + harness.DISPATCH_LABELS[label]
            hook(5, addr, f"dispatch_{label}")
    glyph_base = harness.DISPATCH_ADDR + harness.DISPATCH_LABELS["glyph_entry"]
    for offset, label in ((10, "glyph_active_branch"), (12, "glyph_active_pop"),
                          (14, "glyph_active_call"), (20, "glyph_active_return"),
                          (30, "glyph_after_call")):
        hook(5, glyph_base + offset, label)
    hook(harness.FONT_BANK, harness.ROUTINE_ADDR, "vwf_entry")
    hook(harness.FONT_BANK, harness.ROUTINE_ADDR + harness.ASM_LABELS["done"], "vwf_done")

    before = {"frame": pb.frame_count, "state": pb.memory[0xFFD4],
              "source_bank": pb.memory[0xC706],
              "source_ptr": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
              "queue_ptr": pb.memory[0xC748] | (pb.memory[0xC749] << 8)}
    nd.press(pb, "a")
    for _ in range(900):
        pb.tick(1, True)
    pb.screen.image.save(ROOT / "work" / "vwf" / "handoff_after_900.png")
    after = {"frame": pb.frame_count, "state": pb.memory[0xFFD4],
             "source_bank": pb.memory[0xC706],
             "source_ptr": pb.memory[0xC707] | (pb.memory[0xC708] << 8),
             "queue_ptr": pb.memory[0xC748] | (pb.memory[0xC749] << 8),
             "pc": pb.register_file.PC, "sp": pb.register_file.SP}
    OUT.write_text(json.dumps({"before": before, "after": after, "trace": trace}, indent=2),
                   encoding="utf-8")
    pb.stop(save=False)
    print(json.dumps({"before": before, "after": after, "trace_events": len(trace),
                      "trace_file": str(OUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
