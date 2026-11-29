#!/usr/bin/env python3
"""CONCEPT ONLY - not wired into the engine.

Prototype of the next-definition-step sprite approach: ANTIC Mode 4
character-based sprites. Each character cell (4x8 px) carries 2 bits per
pixel, giving 3 playfield colors + background per cell - enough for a
real skin tone on faces, plus suit + metal + outline colors on one
sprite. Cost: characters are blitted into screen RAM (draw/clear per
move), movement granularity is one cell horizontally unless the playfield
is fine-scrolled, and sprite-vs-playfield collision needs playfield
carve-outs. This preview exists to decide whether we commit to it.

Grid: 16 wide x 24 rows; '.'=background, '1'=suit blue, '2'=silver,
'3'=skin.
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
    "....23333332....",
    "....23333332....",
    "....23133132....",
    "....23333332....",
    "....23333332....",
    ".....233332.....",
    "......2332......",
    "....11233211....",
    "...1122222211...",
    "..111222222111..",
    "..111222222111..",
    "..111122221111..",
    "..11.122221.11..",
    "..33.122221.33..",
    ".....122221.....",
    "....11111111....",
    "....111..111....",
    "....111..111....",
    "....111..111....",
    "...2222..2222...",
]


def main():
    root = os.path.join(os.path.dirname(__file__), "..")
    for row in HD_ACE:
        assert len(row) == 16, row
        assert all(c in ".123" for c in row), row
    assert len(HD_ACE) == 24

    scale = 16
    width = 2 * (16 * scale) + 3 * scale
    height = 24 * scale + 2 * scale
    pal = [(0, 0, 0), (48, 96, 224), (200, 204, 216), (228, 172, 132)]
    px = [[0] * width for _ in range(height)]
    for fy, xoff in ((0, scale), (0, 16 * scale + 2 * scale)):
        for ry, row in enumerate(HD_ACE):
            for rx, ch in enumerate(row):
                v = 0 if ch == "." else int(ch)
                for dy in range(scale):
                    for dx in range(scale):
                        px[fy + ry * scale + dy][xoff + rx * scale + dx] = v
    write_png(os.path.join(root, "previews", "hd_ace.png"), width, height, pal, px)
    print("[OK] concept preview -> previews/hd_ace.png "
          "(ANTIC mode 4 char-sprite: suit + silver + skin)")


if __name__ == "__main__":
    main()
