#!/usr/bin/env python3
"""CONCEPT ONLY - not wired into the engine.

Prototype of the next-definition-step sprite approach: ANTIC Mode 4
character-based sprites, drawn LARGE (16x32) with a 1px dark outline.
Each character cell (4x8 px) carries 2 bits per pixel: 3 playfield
colors + background per cell. The outline is a computed 1px contour of
outline color around the silhouette (and in creases between limbs), not
background showing through - the preview backdrop is a stand-in room
tone so the outline is visible.

Costs vs PMG players: software blitting into screen RAM, one-cell
movement granularity unless the playfield is fine-scrolled, playfield
collision carve-outs.

Grid: 16 wide x 32 rows; '.'=background, '1'=suit blue, '2'=silver,
'3'=skin. '4' (outline) is derived, never drawn by hand.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import write_png  # noqa: E402
from tiles import draw_label  # noqa: E402

HD_ACE = [
    "................",
    ".....222222.....",
    "....22222222....",
    "....22222222....",
    "....22222222....",
    "....23333332....",
    "....23113112....",
    "....23113112....",
    "....23333332....",
    "....233..332....",
    ".....233332.....",
    "......2332......",
    ".....112211.....",
    "...2211221122...",
    "..222122221222..",
    "..221222222122..",
    "..221222222122..",
    "..111222222111..",
    "..111222222111..",
    "..11.122221.11..",
    "..33.122221.33..",
    "..33.122221.33..",
    ".....122221.....",
    "....12222221....",
    "....11111111....",
    "....111..111....",
    "....111..111....",
    "....111..111....",
    "....111..111....",
    "....111..111....",
    "...2222..2222...",
    "...2222..2222...",
]


def add_outline(grid, outline="4"):
    """Return a copy with a 1px contour: every empty cell 8-adjacent to a
    filled cell becomes outline color (creases between limbs included)."""
    h, w = len(grid), len(grid[0])
    out = [list(row) for row in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] != ".":
                continue
            near = False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and grid[ny][nx] != ".":
                        near = True
            if near:
                out[y][x] = outline
    return ["".join(r) for r in out]


def render(grid, scale, pal):
    h = len(grid)
    w = len(grid[0])
    px = [[0] * w * scale for _ in range(h * scale)]
    for ry, row in enumerate(grid):
        for rx, ch in enumerate(row):
            v = 0 if ch == "." else int(ch)
            for dy in range(scale):
                for dx in range(scale):
                    px[ry * scale + dy][rx * scale + dx] = v
    return px


def main():
    root = os.path.join(os.path.dirname(__file__), "..")
    for row in HD_ACE:
        assert len(row) == 16, row
        assert all(c in ".123" for c in row), row
    assert len(HD_ACE) == 32

    grid = add_outline(HD_ACE)

    scale = 16
    # Comparison sheet: old style (black bg, gaps = bg) vs outlined+room tone.
    # Palette: 0 black, 1 blue, 2 silver, 3 skin, 4 outline, 5 room tone.
    pal_cmp = [(0, 0, 0), (48, 96, 224), (200, 204, 216), (228, 172, 132),
               (12, 12, 20), (88, 96, 120)]
    gap = scale
    old_px = render(HD_ACE, scale, pal_cmp)
    px_new = []
    for row in grid:
        line = []
        for ch in row:
            v = {".": 5, "1": 1, "2": 2, "3": 3, "4": 4}[ch]
            line.extend([v] * scale)
        px_new.extend([line] * scale)
    width = 16 * scale * 2 + gap * 3
    height = 32 * scale + 6 * scale
    px = [[5] * width for _ in range(height)]
    for y in range(32 * scale):
        for x in range(16 * scale):
            px[scale + y][gap + x] = old_px[y][x]
            px[scale + y][gap * 2 + 16 * scale + x] = px_new[y][x]
    draw_label(px, gap, scale // 2 + 2, "OLD: BG=GAPS", 1, px_size=4)
    draw_label(px, gap * 2 + 16 * scale, scale // 2 + 2, "NEW: 1PX OUTLINE", 1, px_size=4)
    write_png(os.path.join(root, "previews", "hd_ace_compare.png"),
              width, height, pal_cmp, px)
    print("[OK] comparison -> previews/hd_ace_compare.png")

    # Single view: outlined figure on room-tone backdrop.
    width = 16 * scale + 2 * scale
    height = 32 * scale + 2 * scale
    pal = [(88, 96, 120), (48, 96, 224), (200, 204, 216), (228, 172, 132),
           (12, 12, 20)]
    px = [[0] * width for _ in range(height)]
    for ry, row in enumerate(grid):
        for rx, ch in enumerate(row):
            v = 0 if ch == "." else int(ch)
            for dy in range(scale):
                for dx in range(scale):
                    px[scale + ry * scale + dy][scale + rx * scale + dx] = v
    write_png(os.path.join(root, "previews", "hd_ace.png"), width, height, pal, px)
    print("[OK] large concept preview -> previews/hd_ace.png "
          "(16x32, computed 1px outline, room-tone backdrop)")


if __name__ == "__main__":
    main()
