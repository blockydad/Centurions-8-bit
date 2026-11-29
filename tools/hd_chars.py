#!/usr/bin/env python3
"""HD character sprite data for the glyph-cache blitter (gameplay).

Characters are 16x32 grids in ANTIC mode 4 pixels (2bpp). Gameplay cache
glyphs are drawn through multicolor screen codes (code 128+slot), so each
cell shows: '1'=suit (COLPF0), '2'=metal (COLPF1), '3'=skin (COLPF3),
'.'=transparent (tile shows through). The 1px outline from the concept
previews is NOT in gameplay data: a mode 4 cell gives only 3 sprite
colors + transparency, and the outline color slot is reserved for skin.
M1 restores outlines with a PMG underlay player (free in gameplay).

Each frame is pre-shifted 0..3 pixels so the engine never shifts data at
runtime. Output is a raw binary blob (loaded by the engine with
DATA ... BYTEFILE; FastBasic's cross-compiler has no INCLUDE statement):

  gen/hd.bin   4 frames x 4 shifts x 160 bytes, frame-major:
               frame fi, shift s starts at offset (fi * 4 + s) * 160.

Engine blitter reads: byte(row, cell) = ADR(hd_bin) + (f*4 + s)*160 + row*5 + cell.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import write_png  # noqa: E402
from hd_sprites import HD_ACE  # noqa: E402

# Leg variants: rows 25-31. Upper body (rows 0-24) is shared.
IDLE = [
    "....111..111....",
    "....111..111....",
    "....111..111....",
    "....111..111....",
    "....111..111....",
    "...2222..2222...",
    "...2222..2222...",
]
WALK_A = [
    "....111..111....",
    "...111....111...",
    "...11......11...",
    "..111......111..",
    "..11........11..",
    ".2222......2222.",
    "................",
]
WALK_B = [
    "....111..111....",
    "....111..111....",
    ".....11111......",
    ".....11111......",
    "......111.......",
    "......2222......",
    "................",
]
JUMP = [
    "....111..111....",
    "....111..111....",
    "....111..111....",
    "...1111..1111...",
    "...2222..2222...",
    "................",
    "................",
]

FRAMES = [HD_ACE[:25] + legs for legs in (IDLE, WALK_A, WALK_B, JUMP)]

CHAR_VAL = {".": 0, "1": 1, "2": 2, "3": 3}


def shifted_rows(grid, s):
    """32 rows x 5 bytes for horizontal shift s (0-3 mode-4 pixels right).

    Sprite pixel j lands at screen x = 4*col0 + s + j, so cell col0+cc,
    pixel k shows sprite pixel 4*cc + k - s.
    """
    out = []
    for row in grid:
        assert len(row) == 16, row
        pv = [CHAR_VAL[c] for c in row]
        for cc in range(5):
            v = 0
            for k in range(4):
                sp = 4 * cc - s + k
                if 0 <= sp < 16:
                    v = (v << 2) | pv[sp]
                else:
                    v <<= 2
            out.append(v)
    return out


def main():
    root = os.path.join(os.path.dirname(__file__), "..")
    for fi, frame in enumerate(FRAMES):
        assert len(frame) == 32, f"frame {fi}: {len(frame)} rows"
        for row in frame:
            assert len(row) == 16, row
            assert all(c in ".123" for c in row), row

    blob = bytearray()
    for fi in range(4):
        for s in range(4):
            data = shifted_rows(FRAMES[fi], s)
            assert len(data) == 160
            blob += bytes(data)
    assert len(blob) == 4 * 4 * 160
    with open(os.path.join(root, "gen", "hd.bin"), "wb") as f:
        f.write(blob)
    print("[OK] gen/hd.bin (4 frames x 4 shifts x 160 bytes)")

    # PMG overlay for gameplay: 4 frames x 3 color planes x 16 rows.
    # Double-line PMG (SDMCTL $2E) packs 2 scanlines per byte and a
    # double-width player (SIZEP=1) packs 2 mode-4 px per bit, so one
    # byte covers 16 px x 2 lines of the 16x32 sprite. Color planes:
    # plane 0 = '1' suit, 1 = '2' metal, 2 = '3' skin. Frame-major, then
    # plane, then row: offset = fi*48 + plane*16 + row.
    pmg = bytearray()
    for fi in range(4):
        for c in (1, 2, 3):
            for r in range(16):
                b = 0
                for p in range(16):
                    hit = False
                    for dy in (0, 1):
                        row = FRAMES[fi][2 * r + dy]
                        if CHAR_VAL[row[p]] == c:
                            hit = True
                    if hit:
                        b |= 0x80 >> (p >> 1)
                pmg.append(b)
    assert len(pmg) == 4 * 3 * 16
    with open(os.path.join(root, "gen", "hd_pmg.bin"), "wb") as f:
        f.write(pmg)
    print("[OK] gen/hd_pmg.bin (4 frames x 3 planes x 16 rows = 192 bytes)")

    # Preview: 4 frames side by side (shift 0), gameplay colors.
    scale = 12
    gap = scale
    pal = [(16, 18, 28), (72, 128, 240), (200, 204, 216), (228, 172, 132)]
    width = 4 * (20 * scale) + 5 * gap
    height = 32 * scale + 2 * gap
    px = [[0] * width for _ in range(height)]
    for fi in range(4):
        xoff = gap + fi * (20 * scale + gap)
        data = shifted_rows(FRAMES[fi], 0)
        for ry in range(32):
            for cc in range(5):
                b = data[ry * 5 + cc]
                for k in range(4):
                    v = (b >> (6 - 2 * k)) & 3
                    for dy in range(scale):
                        for dx in range(scale):
                            px[gap + ry * scale + dy][
                                xoff + cc * 4 * scale + k * scale + dx] = v
    write_png(os.path.join(root, "previews", "hd_frames.png"),
              width, height, pal, px)
    print("[OK] previews/hd_frames.png (4 gameplay frames, shift 0)")


if __name__ == "__main__":
    main()
