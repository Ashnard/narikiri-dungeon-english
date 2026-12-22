# Relocation and re-point: one engine, one table

Status: **verified** - the refactor that introduced it rebuilt the shipped beta19 ROM byte for byte
(SHA-1 `FD146081943FA5B019B78A7428C37B964E821874`), and `check.py` is 18/18.

## Why it exists

The build has always had to move data. A menu glyph list needs more letter slots than its slot count allows, a place
name is longer in English than in Japanese, an item name loses meaning when packed into 3-8 bytes. Each of those is the
same three steps:

1. is the destination **free**? (relocation claims space; it must never overwrite data)
2. write the payload;
3. rewrite **every site** that addressed the old location, so nothing else moves.

Those steps were re-implemented four times, once per structure, each with its own address arithmetic and its own
safety checks:

| tool | what it relocated | pointer it rewrote |
|---|---|---|
| `menu_patch.py` | glyph lists into bank 4's slots | `LD HL,<list>` operand (`u16`) |
| `map_names.py` | place names into bank 1's tail | `17 x y 22 04` record + the `0x32613` array (`rec24`) |
| `form_descriptions.py` | padded descriptions into bank 3's tail | the `0xC674` table (`u16`) |
| `item_names.py` | item names into bank 9's tail | the `0x253F8` table (`u16`) |

So the answer to "this screen needs a repoint" was always "write another script and another guard" - which is the cost
this project kept paying, one beta at a time. It is now **data**:

- **`tools/repoint.py`** - the engine: regions, allocation, validated writes, pointer encoding, `verify()`.
- **`script/repoints.py`** - the table: which regions exist, what text goes where, which sites address it.

## The contract the engine enforces

Every one of these is a hard stop, not a warning:

- a region must be **all zero in the Japan dump**. Free space is claimed, never overwritten;
- a destination must be zero in the dump **and still zero in the build**;
- a site is rewritten only while its bytes are **exactly the dump's** - so a stale offset, or a second step that
  already patched the same bytes, stops the build instead of corrupting a neighbour;
- an in-place rewrite may not exceed the dump's own slot, and the slot's remainder is zero-filled so a shorter English
  cannot leave the Japanese tail behind;
- a relocation whose payload **nothing addresses** is refused (it would be invisible work).

`verify()` then reads every value back out of the finished ROM the way the game would: follow each site's pointer to
the payload and compare. That is what `check.py`'s map-name guard now runs.

## Pointer encodings

A file offset and a 0x4000-window address convert the same way for every bank: `file = bank*0x4000 + (addr - 0x4000)`.
Three encodings cover every case found so far:

| kind | bytes | used by |
|---|---|---|
| `u16` | `lo hi` of a 0x4000-window address | bank 4 glyph lists, the bank 3 and bank 9 tables |
| `rec24` | `lo hi bank` | the map records and the `0x32613` array |

`rec24`'s third byte is the **bank number**, which is why the site search includes it: matching a bare `lo hi` finds
coincidences, and this project has been bitten by a coincidence before. The caller also supplies the proof of a real
site - the record prefix shapes, or the bounds of the array.

## Adding a structure

Two structures are migrated and are the worked examples: the world map's place names (`rec24`, 6 relocated over 29
sites) and the item names (`u16`, 21 relocated over 21 table entries). Adding the next one is a table entry:

```python
shop_at = 0x13C80                                                    # from `--spaces`: all zero in the dump
SHOP_RUNS = Region("bank 4 shop runs", bank=4, start=shop_at, end=0x14000)
...
relocations.append(Relocate(SHOP_RUNS, codes, "shop BUY label", sites=[0x224D7]))
```

and for a site whose address is not already discoverable, `find_u16_sites` / `find_rec24_sites` in the engine, bound to
a table or a code range. Then declare the region in `REGIONS` and let `check.py`'s guard read it back.

**Order matters inside a region.** Payloads are bump-allocated in table order, and the current order is the one the
shipped ROM was built with. Appending is safe; reordering moves every later payload.

## What is not migrated yet

`FREESPACE` in `script/repoints.py` lists the free space the other steps own, with the tool that bump-allocates there,
so a new region never claims space another step is already using:

| region | owner |
|---|---|
| bank 3 tail `0xFA72`..`0x10000` | `form_descriptions.py`, and beta15's `MEL` |
| bank 4 relocated glyph-list slots | `menu_patch.py` (fixed slots, not a bump allocator) |
| bank 126 | `name_patch.py` (the battle vocabulary) |

`form_descriptions.py` computes its payloads at build time (padding depends on the translated string), and
`menu_patch.py`'s screen specs are layout, not relocation, so both keep their logic for now. They can move onto the
engine's primitives later; the invariant to hold is the same one that made this refactor safe - **the rebuilt ROM must
stay byte-identical to the shipped one**, and `check.py` must stay green.

## Free space

`python -X utf8 tools/repoint.py --spaces` prints, in one place:

- the regions this step owns, with the dump's state for each;
- the regions other steps own (do not claim them);
- the largest zero run in every bank.

That is the question that used to cost a probe each time - "where can this string go?" - answered from the dump.
