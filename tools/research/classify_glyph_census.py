"""Runtime-classify the bank-4 Japanese glyph-run census.

`text_census.py` / `audit_japanese.py` decode each bank-4 `[count][tile]...` run through a
statically attributed glyph list.  That is deliberately conservative and can misattribute runs when
a relocated list shares the same tile window, so this script opens representative screens in PyBoy,
hooks the two real tile-run draw paths (bank 4 `0x52FE` and bank 0 `0x0673`), and decodes every
draw through the glyph list actually uploaded (`bank 0 0x0959`) on that screen.

    python -X utf8 tools/research/classify_glyph_census.py [--out work/glyph_census_runtime.json]

Result classes for every census kana run:
  live_english     drawn on a traced screen and the active list decodes it as English/text/symbols
  live_japanese    drawn and still decodes to real kana/kanji (a real untranslated defect)
  not_drawn        no draw observed on any traced screen (stale pointer/data/residue candidate)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "research")]
import nd  # noqa: E402
import text_census as tc  # noqa: E402

GAMEPLAY_STATE = ROOT / "work" / "states" / "gameplay_en.state"
JP_SAVE = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).sav"
TOOL_SHOP_SAVE = ROOT.parent / "tests" / "tool-shop" / "topnd_en_vwf.sav"
COSTUME_SAVE = ROOT.parent / "tests" / "costume-menu-bug" / "test_save.sav"
NAME_STATE = ROOT / "work" / "vwf" / "name_keyboard.state"
SKILL_STATE = ROOT / "work" / "vwf" / "tower_dungeon.state"


class RuntimeList:
    def __init__(self, offset: int, base: int, codes: list[int]):
        self.offset, self.base, self.codes = offset, base, codes

    def glyph(self, tile: int):
        slot = tile - self.base
        if 0 <= slot < len(self.codes):
            return tc.cs.CMAP.get(self.codes[slot], "?")
        return None


def read_list(data: bytes, window_hl: int):
    off = 0x10000 + (window_hl - 0x4000)
    if not (0 <= off < len(data) - 4):
        return None
    head = data[off:off + 3]
    if head[1] != 0x01:
        return None
    end = data.find(b"\0", off + 3, off + 260)
    if end < 0:
        return None
    return RuntimeList(off, head[0] + head[2], list(data[off + 3:end]))


class Tracer:
    def __init__(self, build: Path, data: bytes, state: Path | None = None,
                 save: Path | None = None):
        self.build, self.data = build, data
        self.ram = build.with_suffix(".gbc.ram")
        self.save_src = save
        if save is not None:
            shutil.copyfile(save, self.ram)
        self.pb = nd.new_emulator(build)
        self.active_list: RuntimeList | None = None
        self.records: list[tuple[str, int, str, int, str]] = []
        self.uploads: list[int] = []
        self.route = ""
        if state is not None:
            with state.open("rb") as fh:
                self.pb.load_state(fh)
        self.pb.hook_register(4, 0x52FE, self._on_52fe, None)
        self.pb.hook_register(0, 0x0673, self._on_0673, None)
        self.pb.hook_register(0, 0x0959, self._on_0959, None)

    def _decode(self, run_off: int, dst: int, via: str) -> None:
        if self.active_list is None or not (0 <= run_off < len(self.data)):
            return
        lst = self.active_list
        count = self.data[run_off]
        tiles = self.data[run_off + 1:run_off + 1 + count]
        chars = []
        for tile in tiles:
            if tile == 0:
                chars.append(".")
                continue
            ch = lst.glyph(tile)
            chars.append(ch if ch is not None else f"<{tile:02X}>")
        self.records.append((self.route, run_off, f"{dst:04X}", lst.offset, "".join(chars), via))

    def _on_52fe(self, ctx) -> None:
        r = self.pb.register_file
        run_off = 0x10000 + (r.HL - 0x4000)
        self._decode(run_off, (r.D << 8) | r.E, "52fe")

    def _on_0673(self, ctx) -> None:
        r = self.pb.register_file
        if 0x4000 <= r.HL < 0x8000 and 1 <= r.C <= 0x40:
            run_off = 0x10000 + (r.HL - 0x4000) - 1
            if 0 <= run_off < len(self.data) and self.data[run_off] == r.C:
                self._decode(run_off, (r.D << 8) | r.E, "0673")

    def _on_0959(self, ctx) -> None:
        lst = read_list(self.data, self.pb.register_file.HL)
        if lst is not None:
            self.active_list = lst
            self.uploads.append(lst.offset)

    def advance(self, frames: int) -> None:
        if frames > 1:
            self.pb.tick(frames - 1, False)
        self.pb.tick(1, True)

    def press(self, key: str, hold: int = 6, wait: int = 40) -> None:
        self.pb.button_press(key.upper())
        if hold > 1:
            self.pb.tick(hold - 1, False)
        self.pb.tick(1, True)
        self.pb.button_release(key.upper())
        if wait > 1:
            self.pb.tick(wait - 1, False)
        self.pb.tick(1, True)

    def held(self, key: str, frames: int, settle: int = 30) -> None:
        self.pb.button_press(key.upper())
        if frames > 1:
            self.pb.tick(frames - 1, False)
        self.pb.tick(1, False)
        self.pb.button_release(key.upper())
        if settle > 1:
            self.pb.tick(settle - 1, False)
        self.pb.tick(1, True)

    def settle(self) -> None:
        nd.settle(self.pb)

    def stop(self) -> None:
        self.pb.stop(save=False)
        if self.save_src is not None and self.ram.exists():
            self.ram.unlink()


def pause_route(build: Path, data: bytes, collect: list, routes: dict) -> None:
    def fresh(label: str) -> Tracer:
        if not GAMEPLAY_STATE.exists():
            raise SystemExit(f"missing PyBoy state {GAMEPLAY_STATE}")
        t = Tracer(build, data, state=GAMEPLAY_STATE)
        t.settle()
        t.route = label
        return t

    def finish(t: Tracer, label: str) -> None:
        collect.extend(t.records)
        routes[label] = {"uploads": sorted(set(t.uploads)), "draws": len(t.records)}
        t.stop()

    t = fresh("pause_main"); t.press("b"); t.settle(); finish(t, "pause_main")

    t = fresh("skill_page"); t.press("b"); t.settle(); t.press("a"); t.settle(); t.press("a"); t.settle()
    for k in ("right", "down", "left", "up"):
        t.route = f"skill_page_{k}"; t.press(k); t.settle()
    finish(t, "skill_page")

    t = fresh("equip_page"); t.press("b"); t.settle(); t.press("down"); t.settle()
    t.press("a"); t.settle(); t.press("a"); t.settle()
    for k in ("down", "right", "left"):
        t.route = f"equip_page_{k}"; t.press(k); t.settle()
    finish(t, "equip_page")

    t = fresh("items_page"); t.press("b"); t.settle()
    t.press("down"); t.settle(); t.press("down"); t.settle(); t.press("a"); t.settle()
    for k in ("right", "left", "down", "up", "a"):
        t.route = f"items_page_{k}"; t.press(k); t.settle()
    finish(t, "items_page")

    t = fresh("party_page"); t.press("b"); t.settle()
    for _ in range(3):
        t.press("down"); t.settle()
    t.press("a"); t.settle()
    for k in ("a", "right", "left", "down", "up"):
        t.route = f"party_page_{k}"; t.press(k); t.settle()
    finish(t, "party_page")

    t = fresh("tactics_page"); t.press("b"); t.settle()
    for _ in range(4):
        t.press("down"); t.settle()
    t.press("a"); t.settle()
    for k in ("right", "left", "down", "a"):
        t.route = f"tactics_page_{k}"; t.press(k); t.settle()
    finish(t, "tactics_page")

    t = fresh("stats_detail"); t.press("b"); t.settle()
    for _ in range(5):
        t.press("down"); t.settle()
    t.press("a"); t.settle(); t.press("a"); t.settle()
    for k in ("right", "right", "left", "left", "down", "up", "a"):
        t.route = f"stats_detail_{k}"; t.press(k); t.settle()
    finish(t, "stats_detail")

    t = fresh("pause_prompt"); t.press("b"); t.settle()
    for _ in range(6):
        t.press("down"); t.settle()
    t.press("a"); t.settle(); t.route = "pause_suspended"; t.press("a"); t.settle()
    finish(t, "pause_suspend")


def save_routes(build: Path, data: bytes, collect: list, routes: dict) -> None:
    if TOOL_SHOP_SAVE.exists():
        t = Tracer(build, data, save=TOOL_SHOP_SAVE)
        t.route = "boot"
        t.advance(1200)
        t.press("start", wait=90); t.advance(60)
        t.route = "title_menu"; t.press("down", wait=60); t.press("up", wait=60)
        t.route = "title_trade"; t.press("down", wait=60); t.press("a", wait=90)
        t.press("a", wait=60); t.press("b", wait=60)
        t.press("up", wait=60)
        t.route = "title_load_confirm"; t.press("a", wait=120)
        t.press("b", wait=60); t.press("down", wait=60); t.press("down", wait=60)
        t.route = "title_print"; t.press("a", wait=90)
        for _ in range(3):
            t.press("a", wait=70)
        routes["title"] = {"uploads": sorted(set(t.uploads)), "draws": len(t.records)}
        collect.extend(t.records)
        t.stop()
    else:
        routes["title"] = {"uploads": [], "draws": 0, "skipped": "missing tool-shop save"}

    if TOOL_SHOP_SAVE.exists():
        t = Tracer(build, data, save=TOOL_SHOP_SAVE)
        t.advance(1200); t.route = "boot"
        t.press("start", wait=90); t.press("a", wait=120); t.press("a", wait=300)
        t.press("a", wait=80)  # close the tool-shop banner
        # Shop menu
        t.held("up", 170, 30); t.held("right", 20, 30); t.held("up", 80, 30)
        t.press("a", wait=90); t.press("a", wait=90)
        t.route = "shop_menu"
        for k in ("down", "right", "left", "up", "a", "b"):
            t.press(k, wait=80)
        shop_draws = len([r for r in t.records if r[0] == "shop_menu"])
        routes["shop_menu"] = {"uploads": sorted(set(t.uploads)), "draws": shop_draws}
        collect.extend(t.records)
        t.stop()
    else:
        routes["shop_menu"] = {"uploads": [], "draws": 0, "skipped": "missing tool-shop save"}

    if TOOL_SHOP_SAVE.exists():
        t = Tracer(build, data, save=TOOL_SHOP_SAVE)
        t.advance(1200); t.route = "boot"
        t.press("start", wait=90); t.press("a", wait=120); t.press("a", wait=300)
        t.press("a", wait=80); t.press("b", wait=90)
        t.route = "tool_shop_equip"
        t.press("down", wait=40); t.press("a", wait=60); t.press("a", wait=60); t.advance(60)
        equip_draws = len([r for r in t.records if r[0] == "tool_shop_equip"])
        routes["tool_shop_equip"] = {"uploads": sorted(set(t.uploads)), "draws": equip_draws}
        collect.extend(t.records)
        t.stop()
    else:
        routes["tool_shop_equip"] = {"uploads": [], "draws": 0, "skipped": "missing tool-shop save"}


def battle_route(build: Path, data: bytes, collect: list, routes: dict) -> None:
    if not JP_SAVE.exists():
        routes["battle_item_panel"] = {"uploads": [], "draws": 0, "skipped": "missing JP save"}
        return
    t = Tracer(build, data, save=JP_SAVE)
    t.advance(3200); t.route = "boot"
    for k, w in (("start", 90), ("a", 90), ("a", 180), ("a", 60)):
        t.press(k, wait=w)
    for _ in range(3):
        t.held("up", 10, 30)
    prev = t.pb.screen.image.tobytes()
    for _ in range(30):
        t.held("right", 18, 30)
        cur = t.pb.screen.image.tobytes()
        if sum(1 for a, b in zip(prev, cur) if a != b) > 2000:
            break
        prev = cur
    t.advance(60); t.press("a", wait=90)
    for _ in range(4):
        t.held("up", 24, 18)
    for _ in range(70):
        t.press("a", wait=90)
    t.route = "battle_item_panel"
    t.press("b", wait=60); t.press("right", wait=40); t.press("a", wait=80)
    t.press("down", wait=40); t.press("a", wait=90); t.press("down", wait=50)
    for k in ("right", "left", "down", "up"):
        t.press(k, wait=70)
    battle_draws = len([r for r in t.records if r[0] == "battle_item_panel"])
    routes["battle_item_panel"] = {"uploads": sorted(set(t.uploads)), "draws": battle_draws}
    collect.extend(t.records)
    t.stop()


def costume_route(build: Path, data: bytes, collect: list, routes: dict) -> None:
    if not COSTUME_SAVE.exists():
        routes["costume_menu"] = {"uploads": [], "draws": 0, "skipped": "missing costume save"}
        return
    t = Tracer(build, data, save=COSTUME_SAVE)
    t.advance(3200)
    for k, w in (("start", 60), ("a", 60), ("a", 120), ("a", 60)):
        t.press(k, wait=w)
    for _ in range(4):
        t.press("up", wait=28)
    for _ in range(5):
        t.press("left", wait=28)
    t.press("b", wait=100); t.press("b", wait=100)
    for _ in range(5):
        t.press("up", wait=28)
    t.route = "costume_list"; t.press("a", wait=60)
    for _ in range(2):
        t.press("right", wait=28)
    t.route = "costume_info"; t.press("a", wait=60); t.press("a", wait=60); t.advance(120)
    t.route = "costume_return"; t.press("b", wait=60)
    routes["costume_menu"] = {"uploads": sorted(set(t.uploads)), "draws": len(t.records)}
    collect.extend(t.records)
    t.stop()


def misc_states(build: Path, data: bytes, collect: list, routes: dict) -> None:
    for label, state in (("name_keyboard", NAME_STATE), ("tower_dungeon", SKILL_STATE)):
        if not state.exists():
            routes[label] = {"uploads": [], "draws": 0, "skipped": "missing state"}
            continue
        t = Tracer(build, data, state=state)
        t.advance(30); t.route = label
        if label == "tower_dungeon":
            t.press("start", wait=90)
        else:
            for k in ("down", "right", "a", "b"):
                t.press(k, wait=60)
        routes[label] = {"uploads": sorted(set(t.uploads)), "draws": len(t.records)}
        collect.extend(t.records)
        t.stop()


def real_kana(text: str) -> bool:
    return any(tc.is_japanese(ch) and ch != "\u30fb" for ch in text)


def classify(build: Path, out: Path) -> int:
    data = build.read_bytes()
    _lists, runs = tc.census(data)
    kana = {r["offset"]: r for r in runs if r["jp"] >= 2}
    records: list = []
    routes: dict = {}
    pause_route(build, data, records, routes)
    save_routes(build, data, records, routes)
    battle_route(build, data, records, routes)
    costume_route(build, data, records, routes)
    misc_states(build, data, records, routes)

    drawn: dict[int, list] = defaultdict(list)
    for rec in records:
        drawn[rec[1]].append(rec)

    outside_live = []
    for route, run_off, dst, list_off, text, via in records:
        if run_off not in kana and real_kana(text):
            outside_live.append({
                "route": route, "offset": f"{run_off:06X}", "list": f"{list_off:06X}",
                "text": text, "via": via, "dst": dst,
            })
    outside_live = [dict(t) for t in {tuple(sorted(x.items())) for x in outside_live}]

    rows = []
    for off, r in sorted(kana.items()):
        hits = drawn.get(off, [])
        texts = sorted({h[4] for h in hits})
        active_lists = sorted({h[3] for h in hits})
        route_names = sorted({h[0] for h in hits})
        if hits:
            if any(real_kana(t) for t in texts):
                status = "live_japanese"
            elif any(any(ch.isascii() and ch.isalnum() for ch in t) for t in texts):
                status = "live_english"
            else:
                status = "live_symbols"
        else:
            status = "not_drawn"
        rows.append({
            "offset": f"{off:06X}", "list": f"{r['list'].offset:06X}",
            "text": r["text"], "count": r["count"], "jp": r["jp"], "ascii": r["ascii"],
            "ref_kinds": sorted({k for _, k in r["refs"]}),
            "ref_sites": [f"{s:06X}:{k}" for s, k in r["refs"][:8]],
            "status": status,
            "runtime_lists": [f"{x:06X}" for x in active_lists],
            "runtime_routes": route_names,
            "runtime_texts": texts,
        })
    summary = defaultdict(int)
    for row in rows:
        summary[row["status"]] += 1
    payload = {
        "rom": build.name,
        "census_kana_runs": len(rows),
        "routes": routes,
        "summary": dict(summary),
        "live_japanese_outside_census": outside_live,
        "rows": rows,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"census kana runs: {len(rows)}  {dict(summary)}")
    for row in rows:
        if row["status"] == "live_japanese":
            print(f"LIVE JAPANESE {row['offset']} {row['runtime_texts']}")
    for item in outside_live:
        print(f"LIVE JAPANESE OUTSIDE CENSUS {item['offset']} route={item['route']} {item['text']!r}")
    print(f"wrote {out}")
    return 1 if (summary["live_japanese"] or outside_live) else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", type=Path, default=ROOT / "build" / "topnd_en.gbc")
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "glyph_census_runtime.json")
    args = ap.parse_args()
    return classify(args.rom, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
