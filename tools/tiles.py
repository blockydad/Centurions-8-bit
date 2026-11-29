#!/usr/bin/env python3
"""ANTIC Mode 4 character-set tiles for gameplay - v3 shared palette.

Each tile is 8 rows of 4 chars; each char is a 2-bit color pair:
  '0' = background, '1' = PF0, '2' = PF1, '3' = PF2 (and PF3 in MC chars).

Gameplay tiles are always non-multicolor (screen codes < 128), so the
pairs render through the shared playfield palette that character sprites
also use: PF0 = hero suit / cell energy, PF1 = metal, PF2 = terrain.
Terrain ('3') never uses '1' so terrain never flashes in the suit color;
the cell tile deliberately uses '1' so energy cells glow in hero color.

Tile indices follow the original project's legend so the engine constants
stay stable: '-' floor=13, '*' cell=10, '=' platform=80..83, '#' rock=84,
'd' gate=88, '|' wall=92, 'h' ladder=96, '@' beacon=102.

The preview renders every tile at 16x scale with its screen-code index
above and its name below, using a tiny 3x5 bitmap font.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from atarilib import write_png  # noqa: E402

# name -> (index, 8 rows of 4 color-pair chars)
TILES = {
    "empty": (0, ["0000"] * 8),
    "cell": (10, ["0000", "0110", "0110", "0010", "0010", "0110", "0110", "0000"]),
    "floor": (13, ["3333", "3303", "3333", "0333", "3333", "3303", "3333", "3333"]),
    "plat": (80, ["2222", "2222", "2222", "2202", "2222", "2222", "0000", "0000"]),
    "plat2": (81, ["2222", "2022", "2222", "2222", "2202", "2222", "2222", "0000"]),
    "plat3": (82, ["2222", "2222", "2022", "2222", "2222", "2022", "2222", "0000"]),
    "plat4": (83, ["2222", "2222", "2222", "2222", "2002", "2222", "2222", "0000"]),
    "rock": (84, ["3033", "3330", "0333", "3303", "3333", "0330", "3333", "3033"]),
    "gate": (88, ["2020", "2020", "2022", "2020", "2020", "2022", "2020", "2020"]),
    "wall": (92, ["2222", "2222", "2202", "2222", "2222", "2022", "2222", "2222"]),
    "ladder": (96, ["2020", "2323", "2020", "2020", "2323", "2020", "2020", "2323"]),
    "beacon": (102, ["0220", "2332", "2112", "2112", "2112", "2332", "0220", "0000"]),
}

PLAYFIELD_BASE = 0x40  # internal screen codes: chars we use must map to these indices

# Tiny 3x5 bitmap font for preview labels (uppercase + digits).
FONT = {
    "A": ["111", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "110", "100", "110", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["110", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "110", "011"],
    "R": ["110", "101", "110", "110", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["110", "001", "010", "100", "111"],
    "3": ["111", "001", "011", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["011", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "110"],
    " ": ["000", "000", "000", "000", "000"],
}


def draw_label(px, x0, y0, text, color, px_size=2):
    for i, ch in enumerate(text.upper()):
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    for dy in range(px_size):
                        for dx in range(px_size):
                            px[y0 + gy * px_size + dy][
                                x0 + i * (4 * px_size) + gx * px_size + dx] = color


def label_width(text, px_size=2):
    return len(text) * 4 * px_size - px_size


def tile_to_bytes(rows):
    out = []
    for row in rows:
        assert len(row) == 4, row
        b = 0
        for ch in row:
            b = (b << 2) | int(ch)
        out.append(b)
    return out


def main():
    root = os.path.join(os.path.dirname(__file__), "..")
    charset = [0] * 1024
    for name, (idx, rows) in TILES.items():
        data = tile_to_bytes(rows)
        for i, b in enumerate(data):
            charset[idx * 8 + i] = b

    # Preview: each tile at 16x scale, index label above, name label below.
    scale = 16
    names = list(TILES)
    col_w = 4 * scale + scale
    width = len(names) * col_w + scale
    lbl_h = 5 * 2
    height = scale + lbl_h + 2 + 8 * scale + 4 + lbl_h + scale
    # 0 dark bg, 1 PF0 suit blue, 2 PF1 metal, 3 PF2 terrain, 4/5 labels
    pal = [(16, 18, 28), (72, 128, 240), (200, 204, 216), (110, 84, 60),
           (255, 255, 255), (120, 120, 140)]
    px = [[0] * width for _ in range(height)]
    for ti, name in enumerate(names):
        idx, rows = TILES[name]
        x0 = scale + ti * col_w + scale // 2
        idx_txt = str(idx)
        draw_label(px, x0 + (4 * scale - label_width(idx_txt)) // 2,
                   scale, idx_txt, 4)
        y0 = scale + lbl_h + 2
        for ry, row in enumerate(rows):
            for rx, ch in enumerate(row):
                for dy in range(scale):
                    for dx in range(scale):
                        px[y0 + ry * scale + dy][x0 + rx * scale + dx] = int(ch)
        name_y = y0 + 8 * scale + 4
        draw_label(px, x0 + (4 * scale - label_width(name)) // 2,
                   name_y, name, 5)
    write_png(os.path.join(root, "previews", "tiles.png"), width, height, pal, px)
    print(f"[OK] {len(names)} tiles -> previews/tiles.png  "
          f"({', '.join(names)})")

    with open(os.path.join(root, "gen", "charset.bin"), "wb") as f:
        f.write(bytes(charset))
    print("[OK] gen/charset.bin (1024 bytes)")

    lines = ["' AUTO-GENERATED by tools/tiles.py - do not edit by hand",
             "' Full 1KB ANTIC Mode 4 charset as 8 x 128-byte arrays,",
             "' engine copies each to CHSET_RAM + n*128.", ""]
    for blk in range(8):
        chunk = charset[blk * 128:(blk + 1) * 128]
        lines.append(f"DATA charset_{blk}() BYTE = " + ",".join(map(str, chunk)))
    with open(os.path.join(root, "gen", "charset_data.bas"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("[OK] gen/charset_data.bas")


if __name__ == "__main__":
    main()
