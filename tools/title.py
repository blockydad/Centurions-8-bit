#!/usr/bin/env python3
"""Title screen (M1, Josh's preferred compact poster) - ANTIC mode 4, 40x24.

Layout (matches docs/reference/title_reference.png):
  rows 0-1   starry sky (dark navy)
  rows 1-7   CENTURIONS arched as a staircase cascade - 24px chunky
             letters, C-E-N and O-N-S each one row lower per letter,
             U-R one row above T-I for the true curve; per-letter
             horizontal
             orange->gold gradient (body left half = pair 01 = PF0, right
             half = pair 10 = PF1), white outline (pair 11 = PF2, plain
             chars), navy backdrop
  row 8      POWER XTREME - 5x7 font, white (reference is white)
  row 9      star gap
  row 10     PRESS START - 5x7 font, white, blinked by the engine
             (band-table poke)
  rows 11-18 X-pose centurion figure (16x32 design scaled x2), suit PF0,
             white highlights PF1, skin PF3 (multicolor cells 128+),
             navy glow backdrop; four 8px players side by side overlay the
             figure with 2 extra colors (dark gold rim shading down the
             whole outer silhouette, silver visor/chest-pack/belt detail
             inside)
  rows 19-20 blue globe with white grid under the figure (32x16 px);
             top-left/top-right/bottom-middle sections green land
  rows 21-23 starry sky fading back to dark navy

DLI timing: ANTIC fires the DLI on the LAST scanline of a mode row, so a
table written during row i colors row i+1. The band tables are therefore
built as T[i] = palette for screen row i+1; screen row 0 shows the engine's
shadow palette until the first DLI (InitTitle must match SHADOW here).

Charset plan: title gets the WHOLE 1KB charset page (gen/title_glyphs.bin,
codes 0-127; code 0 blank). Gameplay tiles are not shown on the title
screen, so glyphs use codes 10-127 and the engine restores the gameplay
charset (gen/charset.bin) on StartGame. HDRender's cache slots 14-38 are refilled
by the blitter during gameplay, so no restore bookkeeping is needed there.

DLI blob (gen/title_dli.bin, 180 B at $B740; table Tn[i] = row i palette):
  +0   DLI: save A/X, INC CNT, poke COLPF0-3 + COLBK from 5 tables
  +48  VBI: PHA, CNT = $FF (the row-0 DLI rolls it to 0), PLA, JMP old VBI
  +56  operand of that JMP - engine patches the saved OS VBI address
  +64  CNT byte
  +65  T0[23] COLPF0 rows 1..23 (T[i] renders on row i+1)
  +88  T1[23] COLPF1, +111 T2[23] COLPF2, +134 T3[23] COLPF3,
  +157 T4[23] COLBK
The engine points VDSLST (+0) and VVBLKI (+48) at the blob and pokes the
blink byte T0[9] at +74 (T[9] renders on row 10 = PRESS START). Offsets
are FIXED; the engine's constants must match (tools/verify_title.py).

PMG overlay (gen/title_pmg.bin, 512 B): double-line resolution, so a
player byte covers 2 scanlines and byte 16 = playfield top. The figure
occupies bytes 60-91 of each 128 B block (PMG_BYTE0; empirically the
overlay top lands exactly on the figure top in Altirra).
Horizontal geometry (verified against Josh's Altirra screenshots, see
tools/check_title_shot.py): ANTIC mode 4 px = 1 color clock (160 px
playfield = 160 clocks), and the normal playfield's left edge is at
HPOS 48. The figure spans cells 16-23 = playfield px 64-95 = HPOS
112-143. One overlay bit = 1 scaled px = 1 clock, so players are
NORMAL width (SIZEP = 0, 8 clocks each) and P0..P3 at HPOS
112/120/128/136 tile the figure exactly. GPRIOR must be 3 (priority
select 11: all players above all playfield) or the overlay hides
behind the figure's own pixels - the engine pokes it every frame.
P0/P3 dark gold on the outer quarters, P1/P2 silver inside.
'5' (silver) only in 4-11 - the generator asserts this. Base glyphs
map '4'->'1', '5'->'2' (the overlay covers those pixels; keeps the
charset 2bpp-valid).

Outputs: gen/title.bin (960), gen/title_glyphs.bin (1024),
gen/title_dli.bin (180), gen/title_pmg.bin (512),
previews/title.png (band-accurate render with player overlay).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import write_png  # noqa: E402

BLOB_ADDR = 0xB740
OFF_DLI = 0
OFF_VBI = 48
OFF_OLD = 56
OFF_CNT = 64
OFF_T0 = 65
BLINK_IDX = 9            # T0 index displayed on row 10 (PRESS START)
BLOB_LEN = 180
BANDS = 23

# PMG overlay: P0..P3 blocks of 128 B in gen/title_pmg.bin. Double-line
# byte j displays on scanlines 2j/2j+1; the figure top lands on byte 60
# (verified empirically against Altirra screenshots). ANTIC mode 4 px =
# 1 color clock and the playfield left edge = HPOS 48, so the figure
# (cells 16-23 = playfield px 64-95) spans HPOS 112-143. Players are
# NORMAL width (SIZEP = 0: 1 clock per bit = 1 scaled px) and P0..P3 at
# HPOS 112/120/128/136 tile the figure left to right. GPRIOR = 3 puts
# the players above the figure's playfield pixels.
# P0/P3 dark gold on the outer quarters, P1/P2 silver inside.
PMG_BYTE0 = 60
PMG_HPOS = (112, 120, 128, 136)
PMG_COLORS = (0x26, 0x0A, 0x0A, 0x26)

# Chunky 6x12 design letters, scaled x2 -> 12x24 screen px.
LETTERS = {
    "C": [".####.", "#.....", "#.....", "#.....", "#.....", "#.....",
          "#.....", "#.....", "#.....", "#.....", "#.....", ".####."],
    "E": ["######", "#.....", "#.....", "#.....", "#.....", "#####.",
          "#.....", "#.....", "#.....", "#.....", "#.....", "######"],
    "N": ["#....#", "#....#", "##...#", "##...#", "#.#..#", "#.#..#",
          "#..#.#", "#..#.#", "#...##", "#...##", "#....#", "#....#"],
    "T": ["######", "..##..", "..##..", "..##..", "..##..", "..##..",
          "..##..", "..##..", "..##..", "..##..", "..##..", "..##.."],
    "U": ["#....#", "#....#", "#....#", "#....#", "#....#", "#....#",
          "#....#", "#....#", "#....#", "#....#", "#....#", ".####."],
    "R": ["#####.", "#....#", "#....#", "#....#", "#####.", "#..#..",
          "#..#..", "#.#...", "#.#...", "#..#..", "#...#.", "#....#"],
    "I": ["######", "..##..", "..##..", "..##..", "..##..", "..##..",
          "..##..", "..##..", "..##..", "..##..", "..##..", "######"],
    "O": [".####.", "#....#", "#....#", "#....#", "#....#", "#....#",
          "#....#", "#....#", "#....#", "#....#", "#....#", ".####."],
    "S": [".#####", "#.....", "#.....", "#.....", "#.....", "#####.",
          ".....#", ".....#", ".....#", ".....#", "#.....", "#####."],
}

SMALL_FONT = {  # 5x7, one string per row
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
}

# X-pose centurion, 16x32 design px: '1' suit, '2' highlight, '3' skin,
# '4' player-overlay dark gold (design px 0-3/12-15 only), '5' silver
# (design px 4-11 only).
XPOSE = [
    "44....2222....44",
    "44...255552...44",
    "44...233332...44",
    ".44..233332..44.",
    ".44...2332...44.",
    "..4...2222...4..",
    "..44.222222.44..",
    "...4121111214...",
    "....12555521....",
    "....12555521....",
    ".....211112.....",
    ".....211112.....",
    ".....255552.....",
    "....22111122....",
    "....11....11....",
    "...41......14...",
    "...41......14...",
    "..44........44..",
    "..44........44..",
    "..44........44..",
    ".44..........44.",
    ".44..........44.",
    ".44..........44.",
    ".24..........42.",
    "44............44",
    "44............44",
    "44............44",
    "444..........444",
    "4444........4444",
    "4444........4444",
    "4224........4224",
    "4224........4224",
]

STARS = [(0, 5), (0, 12), (0, 18), (0, 24), (0, 31), (0, 36),
         (6, 14), (6, 26), (7, 10), (7, 30), (9, 6), (9, 33),
         (21, 4), (21, 35), (22, 12), (22, 27)]

# Per-screen-row palettes (PF0, PF1, PF2, PF3, BAK). Navy gradient:
# $80 rows 0-2, $82 through the logo/subtitle, $84 glow behind the
# figure and globe, easing back to $80 at the bottom.
SHADOW = (0x0E, 0, 0, 0, 0x80)
LOGO = (0x2A, 0x1E, 0x0E, 0x0E, 0x82)
SUBTITLE = (0x0E, 0, 0, 0, 0x82)
PROMPT = (0x0E, 0, 0, 0, 0x82)
FIG_TOP = (0x2A, 0x0E, 0, 0x28, 0x84)
FIG_BOT = (0x2A, 0x0E, 0, 0x28, 0x84)
GLOBE = (0x0E, 0xCA, 0x8A, 0, 0x84)
SKY2 = (0x0E, 0, 0, 0, 0x82)
DEEP = (0x0E, 0, 0, 0, 0x80)


def row_palette(r):
    """Palette displayed on screen row r (0..23). Row 0 is the engine's
    shadow palette (InitTitle must keep POKE 712, $80 in sync)."""
    if r == 0:
        return SHADOW
    if r <= 7:
        return LOGO
    if r == 8:
        return SUBTITLE
    if r <= 10:
        return PROMPT
    if r <= 14:
        return FIG_TOP
    if r <= 18:
        return FIG_BOT
    if r <= 20:
        return GLOBE
    if r <= 22:
        return SKY2
    return DEEP


def bands():
    """DLI tables T[0..22]; T[i] is poked at the end of row i and so
    renders on screen row i+1 (row 23 inherits row 22's DLI state)."""
    b = [row_palette(r + 1) for r in range(23)]
    assert len(b) == BANDS
    return b


def scaled_letter(ch):
    rows = LETTERS[ch]
    out = []
    for r in rows:
        assert len(r) == 6, r
        out.append("".join(c * 2 for c in r))
        out.append("".join(c * 2 for c in r))
    return out  # 24 rows x 12 px, '#' = body


def compose_letter(ch):
    """24x14 grid of '.123': 1=PF0 (left body), 2=PF1 (right body),
    3=PF2 white outline (plain chars, bit-pair 11 = PF2)."""
    body = scaled_letter(ch)
    g = [["." for _ in range(14)] for _ in range(24)]
    for y in range(24):
        for x in range(12):
            if body[y][x] == "#":
                g[y][x] = "1" if x < 6 else "2"
    for y in range(24):
        for x in range(14):
            if g[y][x] != ".":
                continue
            near = any(
                0 <= y + dy < 24 and 0 <= x + dx < 12
                and body[y + dy][x + dx] == "#"
                for dy in (-1, 0, 1) for dx in (-1, 0, 1))
            if near:
                g[y][x] = "3"
    return g


def grid_to_glyph(rows, wide):
    """Rows of '.123' chars -> 8 bytes (2bpp)."""
    assert len(rows) == 8
    out = []
    for row in rows:
        assert len(row) == wide, row
        b = 0
        for ch in row:
            v = 0 if ch == "." else int(ch)
            b = (b << 2) | v
        out.append(b)
    return out


def small_glyph(ch):
    """5x7 letter split across two 4px cells (8px pitch)."""
    rows7 = SMALL_FONT[ch]
    left, right = [], []
    for i in range(8):
        r = rows7[i] if i < 7 else "00000"
        left.append(r[0:4])
        right.append(r[4] + "000")
    return grid_to_glyph(left, 4), grid_to_glyph(right, 4)


def star_glyph():
    rows = ["0000"] * 8
    rows[3] = "0100"
    return grid_to_glyph(rows, 4)


def scaled_rows():
    """64 scaled rows (32 px wide) with overlay marks '4'/'5' intact."""
    out = []
    for r in XPOSE:
        assert len(r) == 16, r
        for x, ch in enumerate(r):
            if ch == "4":
                assert x <= 3 or x >= 12, ("overlay '4' outside P0/P3", x, r)
            elif ch == "5":
                assert 4 <= x <= 11, ("overlay '5' outside P1/P2", x, r)
        out.append("".join(c * 2 for c in r))
        out.append("".join(c * 2 for c in r))
    return out


def scaled_figure():
    """Base-glyph view: overlay marks fold back into suit/highlight so
    the charset stays 2bpp-valid ('4'->'1', '5'->'2')."""
    return ["".join({"4": "1", "5": "2"}.get(c, c) for c in row)
            for row in scaled_rows()]


def figure_pmg():
    """512-byte player overlay: P0 block at offset 0, P1 at 128, P2 at
    256, P3 at 384 (the engine MOVEs it to $BA00 = PMBASE $B8 + $200).
    Quarter q covers scaled px 8q..8q+7; players are 1 bit per pixel, so
    each marked px sets bit 7-bx (bit 7 = leftmost)."""
    fig = scaled_rows()
    pm = bytearray(512)
    for dr in range(64):
        j = PMG_BYTE0 + dr // 2
        for dx in range(32):
            if fig[dr][dx] in "45":
                q, bx = divmod(dx, 8)
                pm[q * 128 + j] |= 0x80 >> bx
    total = sum(bin(b).count("1") for b in pm)
    assert total >= 200, f"overlay lost its shading pass: {total} bits"
    return pm


def globe_grid():
    """32x16 px: blue globe, white rim + grid, green land. The grid
    divides the globe into six sections; top-left, top-right and
    bottom-middle are land. '1'=white rim/grid (PF0), '2'=green land
    (PF1), '3'=blue ocean (PF2; plain cells, pair 11)."""
    W, H = 32, 16
    cx, cy, rx, ry = 15.5, 7.5, 15.0, 7.0

    def land(x, y):
        top = y < 7
        left, mid, right = x < 10, 10 <= x <= 21, x > 21
        return (top and (left or right)) or (not top and mid)

    g = []
    for y in range(H):
        row = []
        for x in range(W):
            ex = (x - cx) / rx
            ey = (y - cy) / ry
            d = ex * ex + ey * ey
            if d > 1.0:
                row.append(".")
            elif d > 0.85 or y == 7 or x in (10, 21):
                row.append("1")
            elif land(x, y):
                row.append("2")
            else:
                row.append("3")
        g.append("".join(row))
    return g


def main():
    root = os.path.join(os.path.dirname(__file__), "..")
    gen = os.path.join(root, "gen")

    pool = list(range(10, 128))
    glyphs = {}

    def take(cell_bytes):
        key = bytes(cell_bytes)
        if key == bytes(8):
            return 0
        if key not in glyphs:
            assert pool, "title glyph pool exhausted"
            glyphs[key] = pool.pop(0)
        return glyphs[key]

    screen = [[0] * 40 for _ in range(24)]
    multi = [[False] * 40 for _ in range(24)]

    # Logo: 10 letters in a staircase arch over rows 1-7, letter i at
    # col i*4 (3 cells + 1 gap); C-E-N and O-N-S cascade one row per
    # letter, U-R ride one row above T-I for a true curve
    ARCH = [3, 2, 1, 0, -1, -1, 0, 1, 2, 3]
    for li, ch in enumerate("CENTURIONS"):
        g = compose_letter(ch)
        x0 = li * 4
        top = 2 + ARCH[li]
        for rr in range(3):
            for cc in range(4):
                px0 = cc * 4
                cell = [("".join(g[rr * 8 + y]) + "....")[px0:px0 + 4]
                        for y in range(8)]
                code = take(grid_to_glyph(cell, 4))
                if code:
                    screen[top + rr][x0 + cc] = code

    # Subtitle + prompt: 5x7 font, 8px pitch (2 cells per letter);
    # POWER XTREME sits right under the arch, PRESS START one row below
    # a star gap
    for text, row in (("POWER XTREME", 8), ("PRESS START", 10)):
        x0 = (40 - len(text) * 2) // 2
        for i, ch in enumerate(text):
            if ch == " ":
                continue
            left, right = small_glyph(ch)
            screen[row][x0 + i * 2] = take(left)
            screen[row][x0 + i * 2 + 1] = take(right)

    # Figure: rows 11-18, cols 16-23 (multicolor cells so pair 11 = PF3 skin)
    fig = scaled_figure()
    for rr in range(8):
        for cc in range(8):
            cell = [fig[rr * 8 + y][cc * 4:cc * 4 + 4] for y in range(8)]
            code = take(grid_to_glyph(cell, 4))
            if code:
                assert screen[11 + rr][16 + cc] == 0
                screen[11 + rr][16 + cc] = code
                multi[11 + rr][16 + cc] = True

    # Globe: rows 19-20, cols 16-23 (plain cells, pair 11 = PF2 blue)
    glo = globe_grid()
    for rr in range(2):
        for cc in range(8):
            cell = [glo[rr * 8 + y][cc * 4:cc * 4 + 4] for y in range(8)]
            code = take(grid_to_glyph(cell, 4))
            if code:
                assert screen[19 + rr][16 + cc] == 0
                screen[19 + rr][16 + cc] = code

    # PMG overlay (players over the figure)
    pmg = figure_pmg()
    with open(os.path.join(gen, "title_pmg.bin"), "wb") as f:
        f.write(bytes(pmg))

    # Stars (placed last; must land on empty sky cells)
    for r, c in STARS:
        assert screen[r][c] == 0, (r, c)
        screen[r][c] = take(star_glyph())

    # --- checks -----------------------------------------------------
    used = set(glyphs.values())
    print(f"[title] glyph codes used: {len(used)} / {len(pool) + len(used)} free")

    flat = bytearray()
    for r in range(24):
        for c in range(40):
            flat.append((128 if multi[r][c] else 0) + screen[r][c])
    assert len(flat) == 960
    with open(os.path.join(gen, "title.bin"), "wb") as f:
        f.write(bytes(flat))

    # Full 1KB title charset page (codes 0-13 blank)
    chrblk = bytearray(128 * 8)
    for key, code in glyphs.items():
        chrblk[code * 8:code * 8 + 8] = key
    with open(os.path.join(gen, "title_glyphs.bin"), "wb") as f:
        f.write(bytes(chrblk))

    # DLI blob
    blob = bytearray(BLOB_LEN)
    d = bytearray()
    d += bytes([0x48, 0x8A, 0x48])                       # PHA TXA PHA
    d += bytes([0xEE, (BLOB_ADDR + OFF_CNT) & 0xFF,
                (BLOB_ADDR + OFF_CNT) >> 8])             # INC CNT
    d += bytes([0xAE, (BLOB_ADDR + OFF_CNT) & 0xFF,
                (BLOB_ADDR + OFF_CNT) >> 8])             # LDX CNT
    for ti, reg in enumerate((0x16, 0x17, 0x18, 0x19, 0x1A)):
        taddr = BLOB_ADDR + OFF_T0 + ti * BANDS
        d += bytes([0xBD, taddr & 0xFF, taddr >> 8])     # LDA Tn,X
        d += bytes([0x8D, reg, 0xD0])                    # STA COLxx
    d += bytes([0x68, 0xAA, 0x68, 0x40])                 # PLA TAX PLA RTI
    assert len(d) <= OFF_VBI, len(d)
    blob[OFF_DLI:OFF_DLI + len(d)] = d
    blob[OFF_VBI:OFF_VBI + 10] = bytes([
        0x48,                                            # PHA (must not
                                                         # clobber the
                                                         # interrupted
                                                         # engine's A)
        0xA9, 0xFF,                                      # LDA #$FF
        0x8D, (BLOB_ADDR + OFF_CNT) & 0xFF,
        (BLOB_ADDR + OFF_CNT) >> 8,                      # STA CNT
        0x68,                                            # PLA
        0x4C, 0x00, 0x00])                               # JMP old VBI
    for ri, band in enumerate(bands()):
        for ci, val in enumerate(band):
            blob[OFF_T0 + ci * BANDS + ri] = val
    assert blob[OFF_T0 + BLINK_IDX] == 0x0E
    with open(os.path.join(gen, "title_dli.bin"), "wb") as f:
        f.write(bytes(blob))
    print(f"[OK] gen/title.bin (960), gen/title_glyphs.bin (1024), "
          f"gen/title_dli.bin ({BLOB_LEN}), gen/title_pmg.bin (512)")

    # --- preview ----------------------------------------------------
    PAL_ORDER = [0x00, 0x80, 0x82, 0x84, 0x0E, 0x1E, 0x28, 0x2A, 0x8A,
                 0xCA, 0x26, 0x0A]
    PAL_RGB = {
        0x00: (0, 0, 0), 0x80: (16, 22, 96), 0x82: (30, 42, 126),
        0x84: (48, 68, 162), 0x0E: (232, 232, 232),
        0x1E: (240, 220, 60), 0x28: (236, 120, 88), 0x2A: (230, 140, 40),
        0x8A: (70, 110, 230), 0xCA: (64, 178, 90),
        0x26: (191, 84, 34), 0x0A: (168, 168, 176),
    }
    pal = {c: i for i, c in enumerate(PAL_ORDER)}
    scale = 8
    W, H = 40 * 4 * scale, 24 * 8 * scale
    px = [[0] * W for _ in range(H)]
    for r in range(24):
        pf = row_palette(r)[:4]
        bak = row_palette(r)[4]
        for c in range(40):
            code = flat[r * 40 + c]
            base = code & 127
            for gy in range(8):
                b = chrblk[base * 8 + gy]
                scanline = 32 + r * 8 + gy
                dr = scanline - 120
                in_fig = 11 <= r <= 18 and 16 <= c <= 23 and 0 <= dr < 64
                for k in range(4):
                    v = (b >> (6 - 2 * k)) & 3
                    ci = -1
                    if in_fig:
                        dx = (c - 16) * 4 + k
                        q, bx = divmod(dx, 8)
                        if pmg[q * 128 + scanline // 2] >> (7 - bx) & 1:
                            ci = pal[PMG_COLORS[q]]
                    if ci < 0:
                        if v == 0:
                            ci = pal[bak]
                        elif v == 3 and code >= 128:
                            ci = pal[pf[3]]
                        elif v == 3:
                            ci = pal[pf[2]]
                        elif v == 2:
                            ci = pal[pf[1]]
                        else:
                            ci = pal[pf[0]]
                    for dy in range(scale):
                        y = r * 8 * scale + gy * scale + dy
                        row = px[y]
                        x0 = c * 4 * scale + k * scale
                        for dx in range(scale):
                            row[x0 + dx] = ci
    write_png(os.path.join(root, "previews", "title.png"), W, H,
              [PAL_RGB[c] for c in PAL_ORDER], px)
    print("[OK] previews/title.png")


if __name__ == "__main__":
    main()
