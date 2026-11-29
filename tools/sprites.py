#!/usr/bin/env python3
"""Fresh sprite designs for Centurions - first-draft candidates.

Each sprite frame is a grid of 8-char strings, one per scanline:
  '.' = empty, '1' = player 0 layer, '2' = player 1 layer,
  '3' = both layers set (overlap -> third color).

All frames are 20 scanlines tall so every character type shares one render
path. Pixel-art here is *candidate* art: the workflow is preview -> feedback
-> revise, per docs/feedback_protocol.md.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import write_png  # noqa: E402

HEIGHT = 20

# ---------------------------------------------------------------------------
# Ace McCloud - agile leader. Blue + white exoframe.
# ---------------------------------------------------------------------------
ACE_IDLE = [
    "...11...",
    "...22...",
    "..1332..",
    "..1332..",
    "...11...",
    "..1111..",
    ".113311.",
    ".1.33.1.",
    ".1.33.1.",
    "...11...",
    "...11...",
    "..1221..",
    "..1..1..",
    "..1..1..",
    "..1..1..",
    "..1..1..",
    "..1..1..",
    ".11..11.",
    ".11..11.",
    "........",
]
ACE_WALK_A = [
    "...11...",
    "...22...",
    "..1332..",
    "..1332..",
    "...11...",
    "..1111..",
    ".113311.",
    ".1.33.1.",
    ".1.33.1.",
    "...11...",
    "...11...",
    "..1221..",
    ".1...1..",
    ".1...1..",
    "1.....1.",
    "1.....1.",
    "1.....1.",
    "11....11",
    "......11",
    "........",
]
ACE_WALK_B = [
    "...11...",
    "...22...",
    "..1332..",
    "..1332..",
    "...11...",
    "..1111..",
    ".113311.",
    ".1.33.1.",
    ".1.33.1.",
    "...11...",
    "...11...",
    "..1221..",
    "...11...",
    "...11...",
    "...11...",
    "..11....",
    "..11....",
    ".11.....",
    ".11.....",
    "........",
]
ACE_JUMP = [
    "...11...",
    "...22...",
    "..1332..",
    "..1332..",
    "...11...",
    "..1111..",
    ".113311.",
    "1..33..1",
    "1..33..1",
    ".1.11.1.",
    "...11...",
    "..1221..",
    "..1..1..",
    ".1....1.",
    ".1....1.",
    "11....11",
    "........",
    "........",
    "........",
    "........",
]

# ---------------------------------------------------------------------------
# Jake Rockwell - heavy weapons. Gold + tan, bulkier silhouette.
# ---------------------------------------------------------------------------
JAKE_IDLE = [
    "..1111..",
    "..1111..",
    ".122221.",
    ".122221.",
    "..1111..",
    ".111111.",
    "11333311",
    "11.33.11",
    "1..33..1",
    "..1111..",
    "..1111..",
    ".122221.",
    ".1.11.1.",
    ".1.11.1.",
    ".1.11.1.",
    ".1.11.1.",
    ".1.11.1.",
    "11.11.11",
    "11.11.11",
    "........",
]
JAKE_WALK_A = [
    "..1111..",
    "..1111..",
    ".122221.",
    ".122221.",
    "..1111..",
    ".111111.",
    "11333311",
    "11.33.11",
    "1..33..1",
    "..1111..",
    "..1111..",
    ".122221.",
    ".1..11..",
    "1....1..",
    "1....1..",
    "1.....1.",
    "......1.",
    "11....11",
    "......11",
    "........",
]
JAKE_WALK_B = [
    "..1111..",
    "..1111..",
    ".122221.",
    ".122221.",
    "..1111..",
    ".111111.",
    "11333311",
    "11.33.11",
    "1..33..1",
    "..1111..",
    "..1111..",
    ".122221.",
    "...11...",
    "...11...",
    "..11....",
    "..11....",
    "..11....",
    ".11.....",
    ".11.....",
    "........",
]
JAKE_JUMP = [
    "..1111..",
    "..1111..",
    ".122221.",
    ".122221.",
    "..1111..",
    ".111111.",
    "11333311",
    "1..33..1",
    "1..33..1",
    "..1111..",
    "..1111..",
    ".122221.",
    ".1....1.",
    "1......1",
    "11....11",
    "........",
    "........",
    "........",
    "........",
    "........",
]

# ---------------------------------------------------------------------------
# Shadow - Ace's cyber-panther sidekick. Small, low, fast (player 2).
# ---------------------------------------------------------------------------
SHADOW_RUN = [
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    ".11.....",
    ".1221...",
    ".13331..",
    ".133311.",
    "..111111",
    "..1..1.1",
    ".1..1..1",
    ".1...11.",
    "11......",
    "........",
]
SHADOW_RUN2 = [
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    ".11.....",
    ".1221...",
    ".13331..",
    ".133311.",
    "..111111",
    "...1..11",
    "..1..1..",
    ".1....1.",
    "....11..",
    "........",
]

# ---------------------------------------------------------------------------
# Doom Drone - hover enemy. Crimson core, dark wings (player 3).
# ---------------------------------------------------------------------------
DRONE_A = [
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "..1111..",
    ".122221.",
    "11333311",
    "1.1331.1",
    "..1221..",
    "..1221..",
    "...11...",
    "...11...",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
]
DRONE_B = [
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "111..111",
    ".122221.",
    "11333311",
    "1.1331.1",
    "..1221..",
    "..1221..",
    "...11...",
    "...11...",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
]

# Palette used for previews only (Atari-approximate RGB).
PALETTE = [
    (0, 0, 0),        # 0 background
    (48, 96, 192),    # 1 layer 0 (blue / gold etc. shown per-sprite below)
    (240, 240, 240),  # 2 layer 1 (white)
    (176, 112, 48),   # 3 overlap
]

SPRITES = {
    "ace":   {"color": (64, 128, 240), "frames": [ACE_IDLE, ACE_WALK_A, ACE_WALK_B, ACE_JUMP]},
    "jake":  {"color": (232, 176, 48), "frames": [JAKE_IDLE, JAKE_WALK_A, JAKE_WALK_B, JAKE_JUMP]},
    "shadow": {"color": (160, 160, 160), "frames": [SHADOW_RUN, SHADOW_RUN2]},
    "drone": {"color": (216, 64, 48), "frames": [DRONE_A, DRONE_B]},
}


def grid_to_layers(grid):
    """Grid strings -> (bytes_p0, bytes_p1), MSB-left."""
    p0, p1 = [], []
    for row in grid:
        assert len(row) == 8, f"row '{row}' is {len(row)} chars, want 8"
        b0 = b1 = 0
        for ch in row:
            b0 <<= 1
            b1 <<= 1
            if ch in "13":
                b0 |= 1
            if ch in "23":
                b1 |= 1
        p0.append(b0)
        p1.append(b1)
    return p0, p1


def render_preview(name, spec, outdir, scale=10):
    frames = spec["frames"]
    w = 8 * scale
    gap = 3 * scale
    width = len(frames) * (w + gap) + gap
    height = HEIGHT * scale + 2 * gap
    px = [[0] * width for _ in range(height)]
    col1 = spec["color"]
    pal = [(0, 0, 0), col1, PALETTE[2], PALETTE[3]]
    for fi, grid in enumerate(frames):
        x0 = gap + fi * (w + gap)
        for ry, row in enumerate(grid):
            for rx, ch in enumerate(row):
                if ch == ".":
                    continue
                idx = {"1": 1, "2": 2, "3": 3}[ch]
                for dy in range(scale):
                    for dx in range(scale):
                        px[gap + ry * scale + dy][x0 + rx * scale + dx] = idx
    write_png(os.path.join(outdir, f"{name}.png"), width, height, pal, px)


def main():
    root = os.path.join(os.path.dirname(__file__), "..")
    outdir = os.path.join(root, "previews")
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(os.path.join(root, "gen"), exist_ok=True)

    lines = ["' AUTO-GENERATED by tools/sprites.py - do not edit by hand",
             "' Each sprite: P0 layer then P1 layer, frames concatenated,",
             "' HEIGHT (=20) bytes per frame. Frame i of sprite S starts at S_p0 + i*HEIGHT.", ""]
    for name, spec in SPRITES.items():
        layers = [grid_to_layers(g) for g in spec["frames"]]
        for p0, p1 in layers:
            assert len(p0) == HEIGHT and len(p1) == HEIGHT
        p0_all = [b for p0, _ in layers for b in p0]
        p1_all = [b for _, p1 in layers for b in p1]
        lines.append(f"DATA {name}_p0() BYTE = " + ",".join(map(str, p0_all)))
        lines.append(f"DATA {name}_p1() BYTE = " + ",".join(map(str, p1_all)))
        render_preview(name, spec, outdir)
        print(f"[OK] {name}: {len(layers)} frame(s) "
              f"({len(p0_all)}+{len(p1_all)} bytes) -> previews/{name}.png")

    with open(os.path.join(root, "gen", "sprites_data.bas"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("[OK] gen/sprites_data.bas")
    print("Review previews/*.png and give feedback before we build on these.")


if __name__ == "__main__":
    main()
