"""Generate the Terror Citadel test room and Jake's sprite as ca65 source.

Output: build/gen/citadel_assets.inc (included by src/citadel.s)
        previews/citadel_room.png and previews/jake_frames.png (art previews)

Coordinates (shared by everything, see CLAUDE.md "one coordinate system"):
  x: 0..159 in ANTIC mode-4 pixels (1 color clock each); sprite HPOS = 48 + x
  y: 0..191 in scanlines from the top of the playfield
  A room cell (character) is 4 px wide and 8 px tall: col = x / 4, row = y / 8.
"""
import os
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "build", "gen")
os.makedirs(OUT, exist_ok=True)

# --------------------------------------------------------------------------
# Room: 40 x 24 cells. '#' stone block (solid), '=' stone ledge top (solid),
# '.' open air. Platform heights are spaced 24 px apart: a full jump clears
# ~28 px, so each ledge is reachable from the one below.
ROOM = [
    "########################################",  # 0
    "#......................................#",  # 1
    "#......................................#",  # 2
    "#......................................#",  # 3
    "#......................................#",  # 4
    "#......................................#",  # 5
    "#......................................#",  # 6
    "#......................................#",  # 7
    "#......................................#",  # 8
    "#......................................#",  # 9
    "#......................................#",  # 10
    "#......................................#",  # 11
    "#......................................#",  # 12
    "#..........................==========..#",  # 13  slab C (top y = 104), walk under
    "#......................................#",  # 14
    "#......................................#",  # 15
    "#...............=========..............#",  # 16  slab B (top y = 128), walk under
    "#......................................#",  # 17
    "#..............................#####...#",  # 18  low ceiling (y 144..151): walk under, bump head
    "#....=========.........................#",  # 19  step A (top y = 152) rising from the floor
    "#....#########.........................#",  # 20
    "#....#########.........................#",  # 21
    "#======================================#",  # 22  floor (top y = 176)
    "########################################",  # 23
]
assert len(ROOM) == 24 and all(len(r) == 40 for r in ROOM)

# Mode-4 characters: 8 bytes, each byte = 4 pixels x 2 bits.
# 0 = background, 1 = PF0 (stone), 2 = PF1 (light edge), 3 = PF2 (mortar)
def char(rows):
    out = []
    for r in rows:
        b = 0
        for ch in r:
            b = (b << 2) | int(ch)
        out.append(b)
    return out

CHARS = {
    ".": char(["0000"] * 8),
    "#": char(["1113", "1113", "1113", "3333", "1311", "1311", "1311", "3333"]),
    "=": char(["2222", "1111", "1113", "3333", "1311", "1311", "1311", "3333"]),
}
CODES = {".": 0, "#": 1, "=": 2}
SOLID = {0: 0, 1: 1, 2: 1}

# Palette (NTSC GTIA values): citadel stone in cold purple-grays.
COLORS = {"PF0": 0x64, "PF1": 0x6A, "PF2": 0x62, "BAK": 0x00,
          "P0": 0x2A, "P1": 0xF2, "P2": 0x3C}   # Jake: orange suit, dark brown, skin

# --------------------------------------------------------------------------
# Jake: 8 px wide, 20 px tall, three hardware players overlaid:
#   o = P0 (orange suit), h = P1 (dark: hair, belt, gloves, boots), s = P2 (skin)
# Drawn facing right; left-facing frames are mirrored.
HEAD = ["...hhh..",
        "..hhhhh.",
        "..hssss.",
        "..hssh s"[:8].replace(" ", "."),
        "...sss..",
        "..oooo.."]
FRAMES = {
    "idle": HEAD + ["oooooooo",
                    "o.oooo.o",
                    "o.oooo.o",
                    "o.oooo.o",
                    "h.hhhh.h",
                    "..oooo..",
                    "..oo.oo.",
                    "..oo.oo.",
                    "..oo.oo.",
                    "..oo.oo.",
                    "..oo.oo.",
                    "..oo.oo.",
                    "..hh.hh.",
                    "..hhh.hhh"[:8]],
    "walk1": HEAD + ["oooooooo",
                     "o.oooo.o",
                     ".ooooo.o",
                     ".ooooo.h",
                     ".hhhhh..",
                     "..oooo..",
                     ".ooo.oo.",
                     ".oo...oo",
                     "oo....oo",
                     "oo.....o",
                     "oo.....o",
                     "o......o",
                     "hh.....h",
                     "hhh....h"],
    "walk2": HEAD + ["oooooooo",
                     "o.oooo.o",
                     "o.ooooo.",
                     "h.ooooo.",
                     "..hhhhh.",
                     "..oooo..",
                     "..oooo..",
                     "...ooo..",
                     "...oo...",
                     "...oo...",
                     "...oo...",
                     "...oo...",
                     "...hh...",
                     "...hhh.."],
    "jump": ["...hhh..",
             "..hhhhh.",
             "o.hssss.",
             "o.hssh.s",
             "o..sss.o",
             "o.oooo.o",
             "oooooooo",
             "..oooo..",
             "..oooo..",
             "..oooo..",
             "..hhhh..",
             ".ooooooo",
             ".oo...oo",
             "oo....oo",
             "oo...hh.",
             "hh...hhh",
             "hhh.....",
             "........",
             "........",
             "........"],
}
ORDER = ["idle", "walk1", "walk2", "jump"]
for k in ORDER:
    assert len(FRAMES[k]) == 20 and all(len(r) == 8 for r in FRAMES[k]), k


def plane(rows, ch, mirror):
    out = []
    for r in rows:
        r = r[::-1] if mirror else r
        b = 0
        for c in r:
            b = (b << 1) | (1 if c == ch else 0)
        out.append(b)
    return out


lines = ["; generated by tools/citadel/make_assets.py - do not edit", ""]
for name, v in COLORS.items():
    lines.append(f"COL_{name} = ${v:02X}")
lines.append("")
lines.append("; room map, 40 x 24 character codes")
lines.append("room_map:")
for r in ROOM:
    lines.append("  .byte " + ",".join(str(CODES[c]) for c in r))
lines.append("")
lines.append("; solidity by character code (0..127)")
lines.append("solid_tab:")
lines.append("  .byte " + ",".join(str(SOLID.get(i, 0)) for i in range(128)))
lines.append("")
lines.append("; Jake frames: 8 frames (idle, walk1, walk2, jump; right then left),")
lines.append("; each 60 bytes = P0 (20 rows), P1 (20 rows), P2 (20 rows)")
lines.append("jake_frames:")
for mirror in (False, True):
    for k in ORDER:
        for ch in "ohs":
            lines.append("  .byte " + ",".join(f"${b:02X}" for b in plane(FRAMES[k], ch, mirror)))
open(os.path.join(OUT, "citadel_assets.inc"), "w").write("\n".join(lines) + "\n")

charset = []
for code in range(128):
    sym = next((s for s, c in CODES.items() if c == code), None)
    charset += CHARS[sym] if sym else [0] * 8
with open(os.path.join(OUT, "citadel_charset.inc"), "w") as f:
    f.write("; generated by tools/citadel/make_assets.py - 128 mode-4 characters\n")
    for i in range(0, 1024, 16):
        f.write("  .byte " + ",".join(f"${b:02X}" for b in charset[i:i + 16]) + "\n")

# --------------------------------------------------------------------------
# previews (approximate colors)
RGB = {0: (0, 0, 0), 1: (110, 90, 130), 2: (170, 150, 190), 3: (60, 45, 75)}
img = Image.new("RGB", (160, 192))
for ry, r in enumerate(ROOM):
    for cx, c in enumerate(r):
        bits = CHARS[c]
        for y in range(8):
            for x in range(4):
                v = (bits[y] >> (6 - 2 * x)) & 3
                img.putpixel((cx * 4 + x, ry * 8 + y), RGB[v])
img.resize((640, 384), Image.NEAREST).save(os.path.join(ROOT, "previews", "citadel_room.png"))
SP = {"o": (230, 120, 20), "h": (70, 45, 25), "s": (240, 180, 140), ".": (20, 20, 40)}
sheet = Image.new("RGB", (8 * 4 + 6 * 3, 20), (60, 60, 60))
for i, k in enumerate(ORDER):
    for y, r in enumerate(FRAMES[k]):
        for x, c in enumerate(r):
            sheet.putpixel((i * 14 + x, y), SP[c])
sheet.resize((sheet.width * 16, sheet.height * 8), Image.NEAREST).save(os.path.join(ROOT, "previews", "jake_frames.png"))
print("assets written")
