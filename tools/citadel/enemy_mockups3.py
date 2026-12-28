"""Dominion concepts, batch 3 (Josh, 2026-12-27): the show's Cybervore
Panther and Groundborg at Dominion size. python3 tools/citadel/enemy_mockups3.py
writes docs/mockups/enemies3_room.png and enemies3_board.png.

Hardware-true, as batches 1-2: each machine is player 3 at double width
(16 px, one colour) plus the missiles as a fifth player (PF3, set per
band) for a second colour - so each takes both spare sprites in its band.
  - Cybervore Panther: charcoal body (black would vanish on the black
    room), gold armour plates and eye; two frames, prowl and pounce.
  - Groundborg: grey, front-on, its chest screen dark, its three visible
    orange wheels (missiles at double width) and orange mouth light."""
import os, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_mockups_render import Screen, STD, SX, SY, G
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "mockups")
UPPER = 12                                     # the upper floor's row (wall to wall)

rows = ["#" * 40]
for r in range(1, 23):
    if r == UPPER:
        rows.append("#" + "=" * 30 + "." * 4 + "=" * 4 + "#")     # a gap to drop through
    else:
        rows.append("#" + "." * 38 + "#")
rows[22] = "#" + "=" * 38 + "#"
rows.append("#" * 40)
assert len(rows) == 24

def dbl_w(r8):                                  # player 3 at double width
    return "".join(ch * 2 for ch in r8)
def dbl_h(rows_):                               # each art row 2 lines
    return [r for r in rows_ for _ in (0, 1)]

PANTHER_PROWL = [dbl_w(r) for r in [     # (Josh: taller, an arched back, the head
    "....XX.X",           #  not so far above it; a cat's face, not a long snout)
    ".X.XXXXX",           # ear; the arch; tail tip
    "XXXXXXXX",           # brow and nose (gold eye)
    "XXXXXXXX",
    ".XXXXXXX",           # the open mouth
    "X.XXXXX.",           # lower jaw
    "...XXXX.",
    "...X.XX.",
    "..XX..X.",           # legs
    "..X...X.",
    "..X...X.",
    "..X...X.",
    ".XX..XX.",
    "........",
    "........",
    "........"]]
PANTHER_POUNCE = [dbl_w(r) for r in [
    "........",
    "........",
    ".X...XX.",           # ear; the arch
    "XXX.XXXX",
    "XXXXXXXX",
    ".XXXXXXX",           # the open mouth
    "X.XXXXX.",
    "...X..XX",           # forelegs reaching, hind legs pushing off
    "..X....X",
    ".X......",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........"]]
def fifth(h, parts):
    out = [["."] * 16 for _ in range(h)]
    for x0, x1, y0, y1 in parts:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                out[y][x] = "X"
    return ["".join(r) for r in out]
PANTHER_GOLD = fifth(16, [(2, 3, 2, 2),            # eye
                          (6, 7, 3, 5),            # collar / shoulder plate
                          (12, 13, 3, 4)])         # haunch plate
PANTHER_GOLD_P = fifth(16, [(2, 3, 3, 3), (6, 7, 4, 6), (12, 13, 4, 5)])

GROUNDBORG = dbl_h([dbl_w(r) for r in [     # (Josh: the wheels a bigger share of him)
    ".X.XX.X.",           # shoulder guns, head top
    "XXXXXXXX",
    "XX....XX",           # the chest screen (dark)
    "XX....XX",
    "XXX..XXX",
    "X.XXXX.X",           # arms
    "XX.XX.XX",           # claws
    "..XXXX..",
    ".XXXXXX.",           # the axle housing
    "........",           # the wheels (fifth player), 10 lines
    "........",
    "........",
    "........",
    "........"]])[:28]

# (Josh: back to the oblong wheels, evenly spaced, equal holes in the
# middle) three missiles at double width, 4 px each, at 0, 6 and 12; 10
# lines tall. A double-width missile's bits are 2 px halves, so it can't
# leave its own middle 2 px dark - the holes come from player 3 instead:
# the body sits 1 px right of the wheels, so its 2 px columns fall on each
# wheel's middle, and in 4 lines across the wheels it draws a hub there
# (player 3 is over the fifth player). The holes are the body's grey.
GB_ORANGE = fifth(28, [(0, 3, 17, 26), (6, 9, 17, 26), (12, 15, 17, 26), (7, 8, 5, 5)])
GROUNDBORG = list(GROUNDBORG)
for y in range(20, 24):                       # hubs: body columns 0, 3, 6 (1 px left of the wheels' middles)
    GROUNDBORG[y] = "".join("X" if x // 2 in (0, 3, 6) else "." for x in range(16))

PAN_Y = 22 * 8 - 14
GB_Y = UPPER * 8 - 27
s = Screen(rows, dict(STD), [(GB_Y // 8, {"PF3": 0x28}), (UPPER + 1, {"PF3": 0x1C}),
                             (22, {"PF3": STD["PF3"]})])
s.hero(18, 22 * 8 - 20, "Jake", "aim")
s.hero(22, UPPER * 8 - 20, "Max", "aim")
s.p3.append((96, PAN_Y, PANTHER_PROWL, 0x04))
s.p3.append((96, PAN_Y, PANTHER_GOLD, 0x1C))
s.p3.append((96, GB_Y, GB_ORANGE, 0x28))          # (drawn first: player 3 is over it)
s.p3.append((97, GB_Y, GROUNDBORG, 0x08))
room = s.render()

s2 = Screen(rows, dict(STD), [(PAN_Y // 8, {"PF3": 0x1C}), (22, {"PF3": STD["PF3"]})])
s2.p3.append((60, PAN_Y - 6, PANTHER_POUNCE, 0x04))
s2.p3.append((60, PAN_Y - 6, PANTHER_GOLD_P, 0x1C))
pounce = s2.render()

try:
    F1 = ImageFont.truetype("DejaVuSans-Bold.ttf", 18); F2 = ImageFont.truetype("DejaVuSans.ttf", 14)
except Exception:
    F1 = F2 = ImageFont.load_default()

def zoom(im, box, k):
    x0, y0, x1, y1 = box
    return im.crop((x0 * SX, y0 * SY, x1 * SX, y1 * SY)).resize(((x1 - x0) * SX * k, (y1 - y0) * SY * k), Image.NEAREST)
def pair(a, b, gap=16):
    out = Image.new("RGB", (a.width + b.width + gap, max(a.height, b.height)), (24, 24, 32))
    out.paste(a, (0, 0)); out.paste(b, (a.width + gap, 0))
    return out
def card(im, title, text, w=520):
    lines = textwrap.wrap(text, 62)
    c = Image.new("RGB", (max(w, im.width + 20), im.height + 44 + 18 * len(lines)), (24, 24, 32))
    c.paste(im, ((c.width - im.width) // 2, 30))
    d = ImageDraw.Draw(c)
    d.text((10, 6), title, fill=(240, 240, 240), font=F1)
    d.multiline_text((10, im.height + 38), "\n".join(lines), fill=(190, 190, 200), font=F2, spacing=4)
    return c

c1 = card(pair(zoom(room, (92, PAN_Y - 4, 116, 22 * 8 + 2), 4), zoom(pounce, (56, PAN_Y - 8, 80, 22 * 8 - 2), 4)),
          "Cybervore Panther: prowl / pounce",
          "14 lines tall, 16 long (Jake 20 tall), its back arched. Charcoal body - true black would vanish on the "
          "room's black - with gold collar, shoulder and haunch plates and a gold eye (the second colour; "
          "its red eye and pink missiles would need a third). Prowls a floor, then springs at a "
          "Centurion in a long, low pounce. 3 hits.", w=540)
c2 = card(zoom(room, (90, GB_Y - 4, 118, UPPER * 8 + 2), 4), "Groundborg",
          "27 lines tall (between Jake's 20 and the Traumatizer's 36). Grey, front-on, on three "
          "evenly spaced orange wheels, 4 px wide and 10 lines tall, each with an equal hub hole in "
          "the middle - grey, the body's colour (the only way to centre it on this hardware). Orange "
          "mouth light; the chest screen dark. Rolls back and forth, firing from its shoulder guns. "
          "4 hits.", w=540)
board = Image.new("RGB", (c1.width + c2.width + 30, max(c1.height, c2.height) + 20), (16, 16, 22))
board.paste(c1, (10, 10)); board.paste(c2, (c1.width + 20, 10))
board.save(os.path.join(OUT, "enemies3_board.png"))

lines = textwrap.wrap("Max on the upper floor with a Groundborg; Jake on the floor with a Cybervore Panther "
                      "(prowling). Each takes player 3 and the fifth player in its own band (the fifth player "
                      "reused band by band, like player 3); its second colour is PF3, set for its rows.", 110)
out = Image.new("RGB", (room.width, room.height + 40 + 18 * len(lines)), (24, 24, 32))
out.paste(room, (0, 0))
d = ImageDraw.Draw(out)
d.text((10, room.height + 8), "Dominion concepts, batch 3, at the game's real size", fill=(240, 240, 240), font=F1)
d.multiline_text((10, room.height + 32), "\n".join(lines), fill=(190, 190, 200), font=F2, spacing=4)
out.save(os.path.join(OUT, "enemies3_room.png"))
print("ok")
