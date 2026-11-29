#!/usr/bin/env python3
"""Title screen (M1, Josh's preferred compact poster) - ANTIC mode 4, 40x24.

Layout (matches docs/reference/title_reference.png):
  rows 0-1   starry sky (dark navy)
  rows 2-4   CENTURIONS - 24px chunky letters, per-letter horizontal
             orange->red gradient (body left half = pair 01 = PF0, right
             half = pair 10 = PF1), white outline (pair 11 = PF2, plain
             chars), black-navy backdrop
  row 6      POWER XTREME - 3x5 font, yellow->orange two-tone per letter
  row 9      PRESS START - white, blinked by the engine (band-table poke)
  rows 10-17 X-pose centurion figure (16x32 design scaled x2), suit PF0,
             white highlights PF1, skin PF3 (multicolor cells 128+)
  rows 18-19 blue globe with white grid under the figure (32x16 px)
  rows 20-23 starry sky fading to black

Charset plan: title gets the WHOLE 1KB charset page (gen/title_glyphs.bin,
codes 0-127; code 0 blank). Gameplay tiles are not shown on the title
screen, so glyphs use codes 10-127 and the engine restores the gameplay
charset (gen/charset.bin) on StartGame. HDRender's cache slots 14-38 are refilled
by the blitter during gameplay, so no restore bookkeeping is needed there.

DLI blob (gen/title_dli.bin, 180 B at $B740; table Tn[i] = row i palette):
  +0   DLI: save A/X, INC CNT, poke COLPF0-3 + COLBK from 5 tables
  +48  VBI: CNT = $FF (the row-0 DLI rolls it to 0), JMP old VBI
  +54  operand of that JMP - engine patches the saved OS VBI address
  +64  CNT byte
  +65  T0[23] COLPF0 rows 0..22 (row 23 inherits row 22)
  +88  T1[23] COLPF1, +111 T2[23] COLPF2, +134 T3[23] COLPF3,
  +157 T4[23] COLBK
The engine points VDSLST (+0) and VVBLKI (+48) at the blob and pokes the
blink byte T0[9] at +74 (row 9 = PRESS START). Offsets are FIXED; the
engine's constants must match (asserted by tools/verify_title.py).

Outputs: gen/title.bin (960), gen/title_glyphs.bin (1024),
gen/title_dli.bin (180), previews/title.png (band-accurate render).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import write_png  # noqa: E402

BLOB_ADDR = 0xB740
OFF_DLI = 0
OFF_VBI = 48
OFF_OLD = 54
OFF_CNT = 64
OFF_T0 = 65
BLINK_IDX = 9            # T0 index of row 9 (PRESS START)
BLOB_LEN = 180
BANDS = 23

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

SMALL_FONT = {  # 3x5
    "P": ["110", "101", "110", "100", "100"],
    "O": ["010", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "E": ["111", "100", "110", "100", "111"],
    "R": ["110", "101", "110", "110", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "T": ["111", "010", "010", "010", "010"],
    "M": ["101", "111", "111", "101", "101"],
    "A": ["111", "101", "111", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
}

# X-pose centurion, 16x32 design px: '1' suit, '2' highlight, '3' skin.
XPOSE = [
    "11....2222....11",
    "11...211112...11",
    "11...233332...11",
    ".11..233332..11.",
    ".11...2332...11.",
    "..1...2222...1..",
    "..11.222222.11..",
    "...1121111211...",
    "....12111121....",
    "....12111121....",
    ".....211112.....",
    ".....211112.....",
    ".....222222.....",
    "....22111122....",
    "....11....11....",
    "...11......11...",
    "...11......11...",
    "..11........11..",
    "..11........11..",
    "..11........11..",
    ".11..........11.",
    ".11..........11.",
    ".11..........11.",
    ".21..........12.",
    "11............11",
    "11............11",
    "11............11",
    "111..........111",
    "1111........1111",
    "1111........1111",
    "1221........1221",
    "1221........1221",
]

STARS = [(0, 5), (0, 18), (0, 24), (0, 31), (1, 10), (1, 26), (1, 36),
         (5, 3), (5, 33), (7, 8), (7, 28), (8, 20), (8, 36),
         (20, 4), (20, 35), (21, 12), (21, 27)]

# DLI band table rows 0..22: (PF0, PF1, PF2, PF3, BAK); row 23 inherits 22.
SKY = (0x0E, 0, 0, 0, 0x84)
LOGO = (0x2A, 0x36, 0x0E, 0, 0x84)
SUBTITLE = (0x1E, 0x2A, 0, 0, 0x82)
PROMPT = (0x0E, 0, 0, 0, 0x82)
FIG_TOP = (0x2A, 0x0E, 0, 0x36, 0x81)
FIG_BOT = (0x2A, 0x0E, 0, 0x36, 0x80)
GLOBE = (0x0E, 0, 0x8A, 0, 0x80)
BLACK = (0, 0, 0, 0, 0x00)


def bands():
    b = []
    for r in range(0, 23):
        if r <= 1:
            b.append(SKY)
        elif 2 <= r <= 4:
            b.append(LOGO)
        elif r == 5:
            b.append(SKY)
        elif r == 6:
            b.append(SUBTITLE)
        elif 7 <= r <= 9:
            b.append(PROMPT)
        elif 10 <= r <= 13:
            b.append(FIG_TOP)
        elif 14 <= r <= 17:
            b.append(FIG_BOT)
        elif 18 <= r <= 19:
            b.append(GLOBE)
        elif 20 <= r <= 21:
            b.append((0x0E, 0, 0, 0, 0x80))
        else:
            b.append(BLACK)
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


def small_glyph(ch, two_tone):
    rows = ["0000"] * 8
    for i, r in enumerate(SMALL_FONT[ch]):
        rows[1 + i] = "".join("1" if (c == "1" and (not two_tone or k == 0))
                              else ("2" if c == "1" else "0")
                              for k, c in enumerate(r)) + "0"
    return grid_to_glyph(rows, 4)


def star_glyph():
    rows = ["0000"] * 8
    rows[3] = "0100"
    return grid_to_glyph(rows, 4)


def scaled_figure():
    out = []
    for r in XPOSE:
        assert len(r) == 16, r
        out.append("".join(c * 2 for c in r))
        out.append("".join(c * 2 for c in r))
    return out  # 64 rows x 32 px


def globe_grid():
    """32x16 px: blue globe, white rim + grid. '1'=white, '2'=blue."""
    W, H = 32, 16
    cx, cy, rx, ry = 15.5, 7.5, 15.0, 7.0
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
            else:
                row.append("2")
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

    # Logo: 10 letters, rows 2-4, letter i at col i*4 (3 cells + 1 gap)
    for li, ch in enumerate("CENTURIONS"):
        g = compose_letter(ch)
        x0 = li * 4
        for rr in range(3):
            for cc in range(4):
                px0 = cc * 4
                cell = [("".join(g[rr * 8 + y]) + "....")[px0:px0 + 4]
                        for y in range(8)]
                code = take(grid_to_glyph(cell, 4))
                if code:
                    screen[2 + rr][x0 + cc] = code

    # Subtitle (two-tone) + prompt (plain white)
    for text, row, tt in (("POWER XTREME", 6, True), ("PRESS START", 9, False)):
        x0 = (40 - len(text)) // 2
        for i, ch in enumerate(text):
            if ch != " ":
                screen[row][x0 + i] = take(small_glyph(ch, tt))

    # Figure: rows 10-17, cols 16-23 (multicolor cells so pair 11 = PF3 skin)
    fig = scaled_figure()
    for rr in range(8):
        for cc in range(8):
            cell = [fig[rr * 8 + y][cc * 4:cc * 4 + 4] for y in range(8)]
            code = take(grid_to_glyph(cell, 4))
            if code:
                assert screen[10 + rr][16 + cc] == 0
                screen[10 + rr][16 + cc] = code
                multi[10 + rr][16 + cc] = True

    # Globe: rows 18-19, cols 16-23 (plain cells, pair 11 = PF2 blue)
    glo = globe_grid()
    for rr in range(2):
        for cc in range(8):
            cell = [glo[rr * 8 + y][cc * 4:cc * 4 + 4] for y in range(8)]
            code = take(grid_to_glyph(cell, 4))
            if code:
                assert screen[18 + rr][16 + cc] == 0
                screen[18 + rr][16 + cc] = code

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
    for ti, reg in enumerate((0x12, 0x13, 0x14, 0x15, 0x1A)):
        taddr = BLOB_ADDR + OFF_T0 + ti * BANDS
        d += bytes([0xBD, taddr & 0xFF, taddr >> 8])     # LDA Tn,X
        d += bytes([0x8D, reg, 0xD0])                    # STA COLxx
    d += bytes([0x68, 0xAA, 0x68, 0x40])                 # PLA TAX PLA RTI
    assert len(d) <= OFF_VBI, len(d)
    blob[OFF_DLI:OFF_DLI + len(d)] = d
    blob[OFF_VBI:OFF_VBI + 8] = bytes([
        0xA9, 0xFF,                                      # LDA #$FF
        0x8D, (BLOB_ADDR + OFF_CNT) & 0xFF,
        (BLOB_ADDR + OFF_CNT) >> 8,                      # STA CNT
        0x4C, 0x00, 0x00])                               # JMP old VBI
    for ri, band in enumerate(bands()):
        for ci, val in enumerate(band):
            blob[OFF_T0 + ci * BANDS + ri] = val
    assert blob[OFF_T0 + BLINK_IDX] == 0x0E
    with open(os.path.join(gen, "title_dli.bin"), "wb") as f:
        f.write(bytes(blob))
    print(f"[OK] gen/title.bin (960), gen/title_glyphs.bin (1024), "
          f"gen/title_dli.bin ({BLOB_LEN})")

    # --- preview ----------------------------------------------------
    PAL_ORDER = [0x00, 0x0E, 0x1E, 0x2A, 0x36, 0x80, 0x81, 0x82, 0x84, 0x8A]
    PAL_RGB = {
        0x00: (0, 0, 0), 0x0E: (232, 232, 232), 0x1E: (240, 220, 60),
        0x2A: (230, 140, 40), 0x36: (205, 60, 70), 0x80: (8, 10, 40),
        0x81: (12, 16, 60), 0x82: (18, 24, 80), 0x84: (26, 34, 105),
        0x8A: (70, 110, 230),
    }
    pal = {c: i for i, c in enumerate(PAL_ORDER)}
    band = bands()
    scale = 8
    W, H = 40 * 4 * scale, 24 * 8 * scale
    px = [[0] * W for _ in range(H)]
    for r in range(24):
        pf = band[r if r < 23 else 22][:4]
        bak = band[r if r < 23 else 22][4]
        for c in range(40):
            code = flat[r * 40 + c]
            base = code & 127
            for gy in range(8):
                b = chrblk[base * 8 + gy]
                for k in range(4):
                    v = (b >> (6 - 2 * k)) & 3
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
