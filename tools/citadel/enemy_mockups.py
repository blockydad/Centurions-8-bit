"""Dominion enemy concepts (Josh, 2026-12-24): python3 tools/citadel/enemy_mockups.py
writes docs/mockups/enemies1_room.png and enemies1_board.png.

Hardware-true: a 40 x 24 room of the game's real characters and colours,
Jake's real sprite, the drone's and the sentry's real art, and four
concepts built only from what the hardware has for them:
  - the Traumatizer (the show's walker, Josh's references): player 3 at
    double width (16 px, green) and the missiles as a fifth player (PF3 -
    set orange on his rows) for the eyes, the chest cone and muzzle flashes;
  - the clinger (new): player 3, hangs from a ceiling on its cable;
  - the floor mine (new): background characters, room colours, its light
    blinking (a sentry trap: shoot it as one passes);
  - the wall cannon (new): background characters set in a wall.
Player 3 is reused band by band down the screen (the v59 test hall's DLI
trick), never two sprite enemies in one band."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_mockups_render import Screen, STD, rgb, SX, SY, W, H, G
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "mockups")

# --- the room: floor (row 22), a high walkway (row 9, left), a middle
# walkway (row 15, right) ---------------------------------------------------
rows = ["#" * 40]
for r in range(1, 22):
    line = ["#"] + ["."] * 38 + ["#"]
    if r == 9:
        for c in range(4, 15): line[c] = "="
    if r == 15:
        for c in range(18, 36): line[c] = "="
    rows.append("".join(line))
rows.append("#" + "=" * 38 + "#")
rows.append("#" * 40)
assert len(rows) == 24

TR_TOP = 22 * 8 - 36                      # the Traumatizer stands on the floor
bands = [(TR_TOP // 8, {"PF3": 0x26}), (22, {"PF3": STD["PF3"]})]   # PF3 orange on his rows
s = Screen(rows, dict(STD), bands)

# --- background-character enemies ------------------------------------------
MINE = ["00000000",
        "00000000",
        "00033000",              # 3: its light (PF2 grey here; blinks)
        "00133100",
        "01222210",
        "12222221",
        "12122121",
        "11111111"]
CANNON = ["11100000",
          "12211000",
          "12222222",
          "13333333",            # the barrel
          "12222222",
          "12211000",
          "11100000",
          "00000000"]
used = {s.code[r][c] & 0x7F for r in range(24) for c in range(40)}
free = [c for c in range(64, 110) if c not in used]
n = s.art(14, 26, MINE, free[0])          # the mine on the middle walkway
s.art(21, 1, CANNON, n)                    # the cannon in the left wall, at floor level

# --- sprites -------------------------------------------------------------------
s.hero(24, 22 * 8 - 20, "Jake", "aim")

DRONE = G["DRONE_FRAMES"]["fly1"]
SENTRY = G["SENTRY_FRAMES"]["walk1"]
CLINGER = (["...X...."] * 6 +              # its cable (as long as it hangs)
           ["..XXX...",
            ".XXXXX..",
            "XX.X.XX.",
            "XXXXXXX.",
            ".X.X.X..",
            "X..X..X.",
            "X.....X.",
            "XX...XX."])
# the Traumatizer: player 3 at double width - 8 columns of 2 px, 36 lines
TR_BODY8 = ["..XXXX..", "..X.XX..", "..XXXX..", "..X..X..", "..XXXX..",
            "X..XX..X", "XXXXXXXX", "XXXXXXXX",
            "XXX..XXX", "XXX..XXX", "XXX..XXX", "XXX..XXX", "XXX..XXX", "XXX..XXX",
            "XXXXXXXX", "X.XXXX.X", "X.XXXX.X",
            "XXX..XXX", "XXX..XXX", "XXX..XXX", "X.X..X.X", "X.X..X.X",
            "..X..X..", "..X..X..", ".XX..XX.",
            "..X..X..", "..X..X..", "..X..X..", "..X..X..", "..X..X..", "..X..X..",
            ".XX..XX.", "XXX..XXX", "X.X..X.X", "XXX..XXX", "XX....XX"]
TR_BODY = ["".join(ch * 2 for ch in r) for r in TR_BODY8]
# the fifth player: four 2 px missiles, placed anywhere - here the eyes,
# the chest cone and the two arm-gun muzzles (flashing when he fires)
TR_FIFTH = ["." * 16 for _ in range(36)]
def dot(y, x0, x1):
    r = list(TR_FIFTH[y])
    for x in range(x0, x1 + 1): r[x] = "X"
    TR_FIFTH[y] = "".join(r)
dot(3, 6, 6); dot(3, 9, 9)                         # eyes
for y in range(8, 13): dot(y, 6, 9)                # the cone
dot(13, 7, 8)
for y in (20, 21): dot(y, 0, 1); dot(y, 14, 15)    # muzzles
assert len(TR_BODY) == 36 and all(len(r) == 16 for r in TR_BODY)

TR_X = 112
COL_TR, COL_CLING = 0xC6, 0x76
s.p3.append((TR_X, TR_TOP, TR_BODY, COL_TR))
s.p3.append((TR_X, TR_TOP, TR_FIFTH, 0x26))
s.p3.append((40, 10 * 8, CLINGER, COL_CLING))                   # under the high walkway
s.p3.append((88, 15 * 8 - 16, SENTRY, 0x16))                    # on the middle walkway
s.p3.append((60, 32, DRONE, 0x34))                              # up top
room = s.render()

# --- labels ------------------------------------------------------------------
try:
    F1 = ImageFont.truetype("DejaVuSans-Bold.ttf", 18); F2 = ImageFont.truetype("DejaVuSans.ttf", 14)
except Exception:
    F1 = F2 = ImageFont.load_default()

def zoom(box, k=3):
    x0, y0, x1, y1 = box
    return room.crop((x0 * SX, y0 * SY, x1 * SX, y1 * SY)).resize(((x1 - x0) * SX * k, (y1 - y0) * SY * k), Image.NEAREST)

import textwrap
def card(im, title, text, w=520):
    lines = textwrap.wrap(text, 62)
    h = im.height + 34 + 18 * len(lines) + 10
    c = Image.new("RGB", (max(w, im.width + 20), h), (24, 24, 32))
    c.paste(im, ((c.width - im.width) // 2, 30))
    d = ImageDraw.Draw(c)
    d.text((10, 6), title, fill=(240, 240, 240), font=F1)
    d.multiline_text((10, im.height + 38), "\n".join(lines), fill=(190, 190, 200), font=F2, spacing=4)
    return c

cards = [
    card(zoom((TR_X - 6, TR_TOP - 4, TR_X + 22, 22 * 8 + 2), 3), "Traumatizer (from the show)",
         "36 lines tall (Jake 20). Green body: player 3 at double width (16 px). Orange eyes, "
         "chest cone and arm-gun flashes: the missiles as a fifth player. Strides along a floor, "
         "fires from both arms. Takes both spare sprites in its band. Shots hurt it."),
    card(zoom((32, 76, 56, 102), 4), "Clinger (new)",
         "Player 3, violet. Hangs on its cable under a walkway, drops when a Centurion passes "
         "underneath, climbs back up. Shoot its cable and it falls - onto a sentry, if timed."),
    card(zoom((100, 15 * 8 - 20, 120, 15 * 8 + 2), 4), "Floor mine (new)",
         "Background characters in the room's colours (no sprite). Its light blinks. Stepping on "
         "it hurts; shoot it and it blows up - a sentry next to it goes with it."),
    card(zoom((0, 21 * 8 - 4, 20, 22 * 8 + 2), 4), "Wall cannon (new)",
         "Background characters set in a wall (no sprite). Fires a bolt along its floor every few "
         "seconds, the muzzle flashing first. Shoot it to wreck it; or duck its shots."),
]
cw = max(c.width for c in cards)
board = Image.new("RGB", (cw * 2 + 30, max(cards[0].height, cards[1].height) + max(cards[2].height, cards[3].height) + 30), (16, 16, 22))
board.paste(cards[0], (10, 10)); board.paste(cards[1], (cw + 20, 10))
y2 = max(cards[0].height, cards[1].height) + 20
board.paste(cards[2], (10, y2)); board.paste(cards[3], (cw + 20, y2))

def framed(im, title, text):
    lines = textwrap.wrap(text, 110)
    out = Image.new("RGB", (im.width, im.height + 40 + 18 * len(lines)), (24, 24, 32))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.text((10, im.height + 8), title, fill=(240, 240, 240), font=F1)
    d.multiline_text((10, im.height + 32), "\n".join(lines), fill=(190, 190, 200), font=F2, spacing=4)
    return out

framed(room, "Dominion enemy concepts, at the game's real size",
       "Jake (floor, left); the wall cannon in the left wall; the Traumatizer on the floor; the floor mine "
       "and a sentry on the middle walkway; a clinger under the high walkway; today's drone up top. Player 3 "
       "is reused band by band, so no two sprite enemies share a band.").save(os.path.join(OUT, "enemies1_room.png"))
board.save(os.path.join(OUT, "enemies1_board.png"))
print("ok")
