"""title_art.py: redraw the title screen's red subtitle box in English.

The title screen is the last Japanese left in the game: the series logo, the red `なりきりダンジョン` box and `©藤島康介`.
The user's ruling (D16) keeps the logo and the copyright line - they are the game's own branding - and translates the
subtitle box. This tool owns that redraw end to end.

Where the box lives
-------------------
The title draws on BG map 0x9C00 with LCDC 0xEF (bit 3 set - the previous session read 0x9800 and concluded the title was
sprite-drawn; it is not). With SCY=104 the box is:

    map row 21 (screen y 64..71): 13 tiles at x 40..143   -> tiles 8E..9A
    map row 22 (screen y 72..79): 12 tiles at x 48..143   -> tiles 9B..A6

i.e. 25 consecutive tiles, in map order, and the artwork is RGB-index art: 0/1 = white, 2 = dark red (96,0,0), 3 = black.
The box's own footprint is x 48..143, y 67..78 with a 1px white border and a ~91 x 10 px interior.

How the box gets on screen
--------------------------
The tiles are not in the ROM verbatim and no common storage transform finds them, so they are produced by the game's
graphics stager. Caught with a VRAM tile-data watchpoint (tools/gbdbg `watchtd`): the record at file 0x10795C, type 1,
length 0x050D, stream 0x107965, whose output is ext RAM 0xB000..0xB6FF; a later VRAM-safe copy routine (bank 0:0x0E38)
moves ext RAM 0xB560..0xB6AF into VRAM tiles 0x8E..0xA6. The stream format is

    mask byte every 8 tokens, consumed LSB first (RRCA)
    bit set   -> one literal byte, written to DE and to the ring at BC
    bit clear -> [ptrlo][ptrhi]: copy ((ptrhi & 0x0F) + 3) bytes from the ring at ((0xA0 | ptrhi >> 4) << 8 | ptrlo),
                 wrapping inside 0xA000..0xAFFF
    DE advances per written byte; BC starts at 0xAFEE and wraps the same way, so the ring holds the output 18 bytes behind
    the write pointer and stays readable ahead of it.

Before streaming, the loader (bank 0:0x2D0 -> bank 1:0x43D7) rebuilds the ring: 0xA000 holds (b,00) four times for
b = 0..255 and 0xA800 holds (b,FF) three times plus b, seven bytes per value - verified byte for byte against a live dump
of all 4 KB at the moment this record starts. The eighteen bytes at 0xAFEE..0xAFFF are the only part the prepass does not
define (they still hold the PREVIOUS record's output); decoding the shipped record is identical whether they are zeroed
or not, and this tool refuses to emit references into them, so the whole patch is reproducible from the ROM alone.

The redraw
----------
The box's 400 bytes are exactly one token span of the record (output 0xB560..0xB6EF), but a span replacement cannot work:
the first token sits inside a mask group whose mask byte precedes the span. So the whole record output is re-encoded with
the box replaced, at exactly the same stream length (0x050D) so the loader stops in the same place. Length depends only on
counts - with T tokens of which R are back-references, length = T + R + ceil(T/8) - so the encoder starts from a greedy
longest match against the ring and then applies output-preserving moves until the length is exact.

    python -X utf8 tools/title_art.py            # check the build holds the current box art (read only)
    python -X utf8 tools/title_art.py --show     # ... and print the composed art as ASCII
    python -X utf8 tools/title_art.py --info     # decode the dump's record and summarise it
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ROM = ROOT / "rom" / "Tales of Phantasia - Narikiri Dungeon (Japan).gbc"
BUILD = ROOT / "build" / "topnd_en.gbc"

# --- the graphics record that draws the title's tile band ------------------------------------------------
REC = 0x10795C            # file offset; type 1, length in the header, stream starts at REC + 9
OUT_START = 0xB000        # the record's output address in ext RAM
OUT_LEN = 1792            # measured by decoding: output covers OUT_START..OUT_START+OUT_LEN-1
BOX_OUT = 0xB560          # first output byte of the 25 box tiles
BOX_LEN = 400             # 25 tiles x 16 bytes
BASE = 0xA000             # the ring window
RING = 0x1000
BC_START = 0xAFEE         # the ring write pointer at record start; the prepass leaves these 18 bytes undefined
LEFTOVER = range(0x0FEE, 0x1000)

# --- the box's geometry on screen -----------------------------------------------------------------------
ROW_A = (13, 40, 64)      # 13 tiles starting at screen x 40, y 64
ROW_B = (12, 48, 72)      # 12 tiles starting at screen x 48, y 72
CANVAS_W, CANVAS_H = 104, 16

# --- the redraw: a condensed 5x7 face, because the interior is ~91 x 10 px and the title is 16 characters ---
TEXT = "NARIKIRI DUNGEON"
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
}
ADVANCE = {"I": 4}        # ink width + 1px gap; the space takes 3 and every other letter 6
DEFAULT_ADVANCE = 6
SPACE_ADVANCE = 3
INK_WHITE = 0             # palette index used for lettering (the border also uses 1)
FILL_RED = 2


class TitleArtError(Exception):
    pass


# --- the record's stream format -------------------------------------------------------------------------

def prepass():
    """The ring the loader builds before this record streams; verified against a live dump of all 4 KB."""
    ring = bytearray(RING)
    for b in range(256):
        ring[b * 8:(b + 1) * 8] = bytes([b, 0, b, 0, b, 0, b, 0])
    for b in range(256):
        off = 0x800 + b * 7
        ring[off:off + 7] = bytes([b, 0xFF, b, 0xFF, b, 0xFF, b])
    return ring


def _pos(addr):
    return (addr - BASE) & 0x0FFF


def decode_record(rom):
    """Decode the shipped record's stream: returns the 1792 bytes it writes to ext RAM."""
    length = rom[REC + 1] | (rom[REC + 2] << 8)
    if rom[REC] != 1:
        raise TitleArtError(f"record type is {rom[REC]}, expected 1 (mask stream)")
    ring = prepass()
    hl, end = REC + 9, REC + 9 + length
    de, bc = OUT_START, BC_START
    out = bytearray()
    ctr, mask = 1, 0
    while hl != end:
        ctr -= 1
        if ctr == 0:
            ctr = 8
            mask = rom[hl]
            hl += 1
        bit = mask & 1
        mask = ((mask >> 1) | (bit << 7)) & 0xFF
        if bit:
            v = rom[hl]
            hl += 1
            out.append(v)
            ring[_pos(bc)] = v
            bc = BASE + ((bc - BASE + 1) & 0xFFF)
            de += 1
        else:
            lo, hi = rom[hl], rom[hl + 1]
            hl += 2
            src = ((0xA0 | (hi >> 4)) << 8) | lo
            for _ in range((hi & 0x0F) + 3):
                v = ring[_pos(src)]
                src = BASE + ((src - BASE + 1) & 0xFFF)
                out.append(v)
                ring[_pos(bc)] = v
                bc = BASE + ((bc - BASE + 1) & 0xFFF)
                de += 1
    if len(out) != OUT_LEN:
        raise TitleArtError(f"record decoded to {len(out)} bytes, expected {OUT_LEN}")
    return bytes(out)


def stream_length(rom):
    return rom[REC + 1] | (rom[REC + 2] << 8)


# --- composing the new art ------------------------------------------------------------------------------

def _tile_pixels(raw):
    px = [[0] * 8 for _ in range(8)]
    for y in range(8):
        lo, hi = raw[y * 2], raw[y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            px[y][x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return px


def _pack_tile(px):
    out = bytearray()
    for y in range(8):
        lo = hi = 0
        for x in range(8):
            if px[y][x] & 1:
                lo |= 1 << (7 - x)
            if px[y][x] & 2:
                hi |= 1 << (7 - x)
        out += bytes([lo, hi])
    return bytes(out)


def _canvas(tiles):
    grid = [[-1] * CANVAS_W for _ in range(CANVAS_H)]
    for first, (count, sx, sy) in ((0, ROW_A), (13, ROW_B)):
        for t in range(count):
            px = _tile_pixels(tiles[first + t])
            ox, oy = sx + t * 8 - 40, sy - 64
            for y in range(8):
                for x in range(8):
                    grid[oy + y][ox + x] = px[y][x]
    return grid


def _store_canvas(grid, tiles):
    out = list(tiles)
    for first, (count, sx, sy) in ((0, ROW_A), (13, ROW_B)):
        for t in range(count):
            ox, oy = sx + t * 8 - 40, sy - 64
            out[first + t] = _pack_tile([[grid[oy + y][ox + x] for x in range(8)] for y in range(8)])
    return out


def _interior(grid):
    """Flood the box's interior from its middle through red (2) and kana (0) pixels; the white border stops it."""
    seen = [[False] * CANVAS_W for _ in range(CANVAS_H)]
    mask = [[False] * CANVAS_W for _ in range(CANVAS_H)]
    start = (72 - 64, 96 - 40)
    stack = [start]
    while stack:
        y, x = stack.pop()
        if not (0 <= y < CANVAS_H and 0 <= x < CANVAS_W) or seen[y][x]:
            continue
        seen[y][x] = True
        if grid[y][x] not in (0, 2):
            continue
        mask[y][x] = True
        stack.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
    return mask


def _text_width():
    return sum(SPACE_ADVANCE if ch == " " else ADVANCE.get(ch, DEFAULT_ADVANCE) for ch in TEXT)


def compose(original_tiles):
    """Return the 25 new tiles: the original box with its interior repainted and the English title set in it."""
    tiles = [original_tiles[i * 16:(i + 1) * 16] for i in range(25)]
    grid = _canvas(tiles)
    mask = _interior(grid)
    xs = [x for y in range(CANVAS_H) for x in range(CANVAS_W) if mask[y][x]]
    ys = [y for y in range(CANVAS_H) for x in range(CANVAS_W) if mask[y][x]]
    width = _text_width()
    if width > max(xs) - min(xs) + 1:
        raise TitleArtError(f"'{TEXT}' needs {width} px, the interior is {max(xs) - min(xs) + 1}")
    for y in range(CANVAS_H):
        for x in range(CANVAS_W):
            if mask[y][x]:
                grid[y][x] = FILL_RED
    left = (min(xs) + max(xs) + 1 - width) // 2
    top = (min(ys) + max(ys) + 1 - 7) // 2
    cx = left
    for ch in TEXT:
        if ch == " ":
            cx += SPACE_ADVANCE
            continue
        if ch not in FONT:
            raise TitleArtError(f"no glyph for {ch!r}")
        for dy, line in enumerate(FONT[ch]):
            for dx, c in enumerate(line):
                if c != "#":
                    continue
                px, py = cx + dx, top + dy
                if not (0 <= py < CANVAS_H and 0 <= px < CANVAS_W) or not mask[py][px]:
                    raise TitleArtError(f"{ch!r} would draw outside the box interior at {px},{py}")
                grid[py][px] = INK_WHITE
        cx += ADVANCE.get(ch, DEFAULT_ADVANCE)
    return b"".join(_store_canvas(grid, tiles)), grid


# --- encoding the replacement stream --------------------------------------------------------------------

def _readable(p, w):
    """Can the encoder rely on ring position p, given the write pointer w?"""
    if p not in LEFTOVER:
        return True
    return ((p - BC_START) & 0xFFF) < ((w - BC_START) & 0xFFF)


def _find_match(ring, w, target, p, index, maxlen=18, minlen=3):
    """Longest back-reference for target[p:], reading only bytes the token cannot overwrite as it goes.

    A token writes its output to the ring as it reads, so a source that reaches the write pointer would read back the
    token's own output. The `(src + n - w) & 0xFFF` test stops the match one step before that (the first encoder version
    omitted it, and the round-trip check caught two bytes of drift 1213 bytes into the record).
    """
    best = None
    for src in index.get(target[p], ()):
        if ((src - w) & 0xFFF) < maxlen:
            continue
        n = 1
        while n < maxlen and p + n < len(target):
            if ring[(src + n) & 0xFFF] != target[p + n]:
                break
            if ((src + n - w) & 0xFFF) < n:
                break
            if not _readable((src + n) & 0xFFF, w):
                break
            n += 1
        if n >= minlen and (best is None or n > best[0]):
            best = (n, src)
    return best


def _build_index(ring):
    index = {}
    for i, b in enumerate(ring):
        index.setdefault(b, []).append(i)
    return index


def _tokenise(target, ring0, w0):
    ring = bytearray(ring0)
    index = _build_index(ring)
    tokens = []
    p, w = 0, w0
    while p < len(target):
        m = _find_match(ring, w, target, p, index)
        if m:
            n, src = m
            tokens.append(("ref", n, src))
            for i in range(n):
                old = ring[w]
                if old != target[p + i]:
                    index[old].remove(w)
                    ring[w] = target[p + i]
                    index.setdefault(target[p + i], []).append(w)
                w = (w + 1) & 0xFFF
            p += n
        else:
            tokens.append(("lit", target[p]))
            old = ring[w]
            if old != target[p]:
                index[old].remove(w)
                ring[w] = target[p]
                index.setdefault(target[p], []).append(w)
            p += 1
            w = (w + 1) & 0xFFF
    return tokens


def _length(T, R):
    return T + R + (T + 7) // 8


def _adjust(tokens, target, want):
    """Pad the encoding to exactly `want` bytes with output-preserving moves."""
    T = len(tokens)
    R = sum(1 for t in tokens if t[0] == "ref")
    for _ in range(4000):
        have = _length(T, R)
        if have == want:
            return tokens
        if have > want:
            raise TitleArtError(f"encoding is {have} bytes, over the {want}-byte budget")
        need = want - have
        best = None
        for i, t in enumerate(tokens):
            if t[0] != "ref":
                continue
            n = t[1]
            d = _length(T + n - 1, R - 1) - have          # ref -> n literals
            if n - 1 >= 1 and 0 < d <= need and (best is None or d > best[0]):
                best = (d, "lits", i)
            if n >= 6:                                     # ref -> two refs
                d = _length(T + 1, R + 1) - have
                if 0 < d <= need and (best is None or d > best[0]):
                    best = (d, "two", i)
        if best is None:
            raise TitleArtError(f"cannot reach {want} bytes from {have}")
        _, kind, i = best
        n, src = tokens[i][1], tokens[i][2]
        off = sum(1 if t[0] == "lit" else t[1] for t in tokens[:i])
        if kind == "lits":
            repl = [("lit", target[off + k]) for k in range(n)]
            T, R = T + n - 1, R - 1
        else:
            half = n // 2
            repl = [("ref", half, src), ("ref", n - half, (src + half) & 0xFFF)]
            T, R = T + 1, R + 1
        tokens = tokens[:i] + repl + tokens[i + 1:]
    raise TitleArtError("move limit reached while padding the stream")


def _encode(tokens):
    stream = bytearray()
    for i in range(0, len(tokens), 8):
        chunk = tokens[i:i + 8]
        mask = 0
        for j, t in enumerate(chunk):
            if t[0] == "lit":
                mask |= 1 << j
        stream.append(mask)
        for t in chunk:
            if t[0] == "lit":
                stream.append(t[1])
            else:
                _, n, src = t
                stream.append(src & 0xFF)
                stream.append((((src >> 8) & 0x0F) << 4) | (n - 3))
    return bytes(stream)


def _replay(tokens, ring0, w0):
    """Run the token list through the decoder's rules; the result must equal the intended output."""
    ring = bytearray(ring0)
    out = bytearray()
    w = w0
    for t in tokens:
        if t[0] == "lit":
            out.append(t[1])
            ring[w] = t[1]
            w = (w + 1) & 0xFFF
        else:
            _, n, src = t
            for i in range(n):
                v = ring[(src + i) & 0xFFF]
                out.append(v)
                ring[w] = v
                w = (w + 1) & 0xFFF
    return bytes(out)


def build_stream(dump):
    """Return (new 25 tiles, replacement stream) for the box art, validated against `dump`."""
    original = decode_record(dump)
    tiles = original[BOX_OUT - OUT_START:BOX_OUT - OUT_START + BOX_LEN]
    new_tiles, _grid = compose(tiles)
    target = bytearray(original)
    s = BOX_OUT - OUT_START
    target[s:s + BOX_LEN] = bytes(new_tiles)
    target = bytes(target)

    ring0 = prepass()
    tokens = _tokenise(target, ring0, _pos(BC_START))
    if _replay(tokens, ring0, _pos(BC_START)) != target:
        raise TitleArtError("greedy encoding does not round-trip")
    tokens = _adjust(tokens, target, stream_length(dump))
    stream = _encode(tokens)
    if len(stream) != stream_length(dump):
        raise TitleArtError(f"stream is {len(stream)} bytes, the record's length is {stream_length(dump)}")
    if _replay(tokens, ring0, _pos(BC_START)) != target:
        raise TitleArtError("padded encoding does not round-trip")
    return new_tiles, stream


def apply(image, dump):
    """Patch `image` (a bytearray) with the redrawn subtitle box; validates against the Japan dump first."""
    length = stream_length(dump)
    old = dump[REC + 9:REC + 9 + length]
    if bytes(image[REC + 9:REC + 9 + length]) != old:
        raise TitleArtError(f"{REC + 9:#08x}: the build does not hold the Japan dump's title record "
                            f"(stale offset, or another patch already touched it)")
    _tiles, stream = build_stream(dump)
    image[REC + 9:REC + 9 + length] = stream
    return f"title box: '{TEXT}' ({len(stream)} stream bytes at {REC + 9:#08x})"


def current_art(rom_bytes):
    """The 400 bytes the build's title record currently draws into VRAM."""
    out = decode_record(rom_bytes)
    s = BOX_OUT - OUT_START
    return out[s:s + BOX_LEN]


def show(tiles):
    lines = []
    for i in range(0, len(tiles), 16):
        px = _tile_pixels(tiles[i:i + 16])
        for y in range(8):
            lines.append("".join(".#+@"[v] for v in px[y]))
    return "\n".join(lines)


def main():
    args = set(sys.argv[1:])
    dump = ROM.read_bytes()
    original = decode_record(dump)
    s = BOX_OUT - OUT_START
    print(f"record {REC:#08x}: type {dump[REC]}, stream length {stream_length(dump)} at {REC + 9:#08x}")
    print(f"output {len(original)} bytes at {OUT_START:#06x}; box tiles at {BOX_OUT:#06x} ({BOX_LEN} bytes)")

    new_tiles, stream = build_stream(dump)
    orig_tiles = [original[s + i * 16:s + (i + 1) * 16] for i in range(25)]
    mask = _interior(_canvas(orig_tiles))
    xs = [x for y in range(CANVAS_H) for x in range(CANVAS_W) if mask[y][x]]
    ys = [y for y in range(CANVAS_H) for x in range(CANVAS_W) if mask[y][x]]
    print(f"interior {max(xs) - min(xs) + 1} x {max(ys) - min(ys) + 1} px at "
          f"x {40 + min(xs)}..{40 + max(xs)}, y {64 + min(ys)}..{64 + max(ys)}")
    print(f"'{TEXT}' is {_text_width()} px wide; replacement stream {len(stream)} bytes "
          f"(record length {stream_length(dump)})")
    print(f"{sum(1 for a, b in zip(original[s:s + BOX_LEN], new_tiles) if a != b)} of {BOX_LEN} box bytes change")

    if "--show" in args:
        print(show(new_tiles))
    if "--info" in args:
        print("--- as shipped:")
        print(show(original[s:s + BOX_LEN]))

    if BUILD.is_file():
        built = BUILD.read_bytes()
        same = current_art(built) == new_tiles
        print("build: " + ("carries the redrawn box" if same else "does NOT carry the redrawn box"))

    if "--apply" in args:
        image = bytearray(BUILD.read_bytes())
        print("== " + apply(image, dump))
        BUILD.write_bytes(bytes(image))
        print(f"== wrote {BUILD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
