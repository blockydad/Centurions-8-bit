#!/usr/bin/env python3
"""CONCEPT ONLY - not wired into the engine.

Prototype of the next-definition-step sprite approach: ANTIC Mode 4
character-based sprites, drawn LARGE (16x32) with an outline. Each
character cell (4x8 px) carries 2 bits per pixel: 3 playfield colors +
background per cell. Background black doubles as the dark outline color,
so the figure gets a real silhouette. This preview exists to decide
whether we commit to it.

Costs vs PMG players: software blitting into screen RAM, one-cell
movement granularity unless the playfield is fine-scrolled, playfield
collision carve-outs.

Grid: 16 wide x 32 rows; '.'=background/outline, '1'=suit blue,
'2'=silver, '3'=skin.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import write_png  # noqa: E402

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


def main():
    root = os.path.join(os.path.dirname(__file__), "..")
    for row in HD_ACE:
        assert len(row) == 16, row
        assert all(c in ".123" for c in row), row
    assert len(HD_ACE) == 32

    scale = 16
    width = 16 * scale + 2 * scale
    height = 32 * scale + 2 * scale
    pal = [(0, 0, 0), (48, 96, 224), (200, 204, 216), (228, 172, 132)]
    px = [[0] * width for _ in range(height)]
    for ry, row in enumerate(HD_ACE):
        for rx, ch in enumerate(row):
            v = 0 if ch == "." else int(ch)
            for dy in range(scale):
                for dx in range(scale):
                    px[scale + ry * scale + dy][scale + rx * scale + dx] = v
    write_png(os.path.join(root, "previews", "hd_ace.png"), width, height, pal, px)
    print("[OK] large concept preview -> previews/hd_ace.png "
          "(ANTIC mode 4 char-sprite, 16x32, outlined)")


if __name__ == "__main__":
    main()
