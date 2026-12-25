"""Dominion enemy concepts, batch 2 (Josh, 2026-12-24): python3
tools/citadel/enemy_mockups2.py writes docs/mockups/enemies2_room.png and
enemies2_board.png.

Hardware-true, as batch 1 (enemy_mockups.py): two new sprite enemies on
player 3 (reused band by band) and the sentry traps that need new pieces,
drawn as background characters in the room's colours:
  - the ceiling crawler (player 3): scuttles upside down under a walkway;
  - the hover probe (player 3): drifts in a slow wave, fires at you;
  - the crusher: a weight hung on a chain - shoot the chain;
  - the floor hatch over a pit - shoot its catch and it swings open;
  - the power switch and a strip of electric floor - shoot the switch."""
import os, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_mockups_render import Screen, STD, SX, SY, G
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "mockups")
FLOOR = 20                                    # the floor's row; a pit under the hatch

def room_rows():
    rows = ["#" * 40]
    for r in range(1, 24):
        line = ["#"] + ["."] * 38 + ["#"]
        if r == 9:
            for c in range(4, 16): line[c] = "="
        if r == FLOOR:
            line = ["#"] + ["="] * 38 + ["#"]
        if r > FLOOR:
            line = ["#"] * 40
            if r < 23:
                for c in range(26, 29): line[c] = "."
        rows.append("".join(line))
    return rows

# background-character pieces (pixel strings: 0 BAK, 1 PF0 steel, 2 PF1 ice,
# 3 PF2 grey - or PF3 where the cell is inverse)
CHAIN = ["00011000", "00100100", "00100100", "00011000"] * 2          # 2 cells wide
CRUSH = [
    "000000000002200000000000",
    "000000000022220000000000",
    "222222222222222222222222",
    "211111111111111111111112",
    "211311111311111311111312",
    "211111111111111111111112",
    "211111111111111111111112",
    "211111111111111111111112",
    "211111111111111111111112",
    "211111111111111111111112",
    "211311111311111311111312",
    "211111111111111111111112",
    "222222222222222222222222",
    "303030303030303030303030",          # its teeth
    "303030303030303030303030",
    "000000000000000000000000"]
HATCH_SHUT = ["111111111111", "122222222221", "122232232221", "111111111111",
              "000000000000", "000000000000", "000000000000", "000000000000"]
HATCH_OPEN = ["100000000001", "100000000001", "100000000001", "100000000001",
              "100000000001", "100000000001", "100000000001", "100000000001"]
# (Josh, 2026-12-24: shades round the lever, a pseudo-3D look) a bevelled
# box - lit edge (ice) top and left, shadow (steel) bottom and right - the
# knob white with a steel shadow, the shaft ice on its lit side and steel
# on its shadow side, a pivot boss shaded the same way. 8 x 16 (2 rows).
SWITCH_UP = ["22222221",
             "20000001",
             "20330001",
             "20331001",
             "20021001",
             "20021001",
             "20002101",
             "20002101",
             "20022211",
             "20012111",
             "20000001",
             "20000001",
             "21111111",
             "00000000",
             "00000000",
             "00000000"]
SWITCH_DN = ["22222221",
             "20000001",
             "20022211",
             "20012111",
             "20021001",
             "20021001",
             "20210001",
             "20210001",
             "23310001",
             "23310001",
             "21100001",
             "20000001",
             "21111111",
             "00000000",
             "00000000",
             "00000000"]
ELEC_OFF = ["1111111111111111", "1222222222222222", "1212121212121212", "1111111111111111",
            "0000000000000000", "0000000000000000", "0000000000000000", "0000000000000000"]
ELEC_ON = ["3003300330033003", "0330033003300330", "3003300330033003", "1111111111111111",
           "0000000000000000", "0000000000000000", "0000000000000000", "0000000000000000"]
# (ELEC_ON's 3s: PF3 - the cells inverse - bright yellow, flickering)

CRAWLER = ["X.X..X.X",
           ".X.XX.X.",
           "..XXXX..",
           ".XXXXXX.",
           "XX.XX.XX",
           ".XXXXXX.",
           "..X..X..",
           ".X....X."]
PROBE = ["..XXXX..",
         ".XXXXXX.",
         "XXXXXXXX",
         "XX.XX.XX",
         "XXXXXXXX",
         ".X.XX.X.",
         "..XXXX..",
         "...XX...",
         "..X..X..",
         "........"]

def build(state_on):
    rows = room_rows()
    s = Screen(rows, dict(STD))
    used = {s.code[r][c] & 0x7F for r in range(24) for c in range(40)}
    free = [c for c in range(64, 110) if c not in used]
    n = free[0]
    for r in (1, 2):
        n = s.art(r, 10, CHAIN, n)                              # the chain, from the ceiling
    n = s.art(3, 8, CRUSH, n)               # the weight (2 rows)
    n = s.art(FLOOR, 26, HATCH_OPEN if state_on else HATCH_SHUT, n)
    n = s.art(FLOOR - 3, 37, SWITCH_DN if state_on else SWITCH_UP, n)
    k0 = n
    n = s.art(FLOOR, 14, ELEC_ON if state_on else ELEC_OFF, n)
    if state_on:
        for c in range(14, 18):
            s.put(FLOOR, c, s.code[FLOOR][c] | 0x80)          # PF3 on these cells
    s.hero(28, FLOOR * 8 - 20, "Jake", "aim")
    s.p3.append((48, 9 * 8 - 16, G["SENTRY_FRAMES"]["walk1"], 0x16))   # under the crusher
    s.p3.append((40, 10 * 8, CRAWLER, 0x58))                           # under the walkway
    s.p3.append((96, 92, PROBE, 0xE8))                                 # mid-room
    return s

shut, live = build(False).render(), build(True).render()
STD_PF3 = STD["PF3"]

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

cards = [
    card(zoom(shut, (34, 74, 58, 96), 4), "Ceiling crawler (new)",
         "Player 3, magenta. Scuttles upside down along the underside of a walkway; when it's "
         "over a Centurion it drops a spark straight down. Shoot it from below."),
    card(zoom(shut, (88, 86, 112, 106), 4), "Hover probe (new)",
         "Player 3, yellow. Drifts through the air in a slow wave and fires a shot towards the "
         "Centurion now and then. Two hits."),
    card(zoom(shut, (28, 4, 72, 74), 2), "Crusher (sentry trap)",
         "Background characters. A spiked weight hangs on a chain over a walkway. Shoot the chain "
         "as a sentry walks under it: the weight drops and flattens it. Then it's a step to climb on."),
    card(pair(zoom(shut, (100, 150, 124, 184), 2), zoom(live, (100, 150, 124, 184), 2)),
         "Floor hatch (sentry trap): shut / open",
         "Background characters. A hatch in the floor over a pit, its catch a small grey stud. "
         "Shoot the catch as a sentry crosses: it swings open and the sentry falls in."),
    card(pair(zoom(shut, (50, 148, 78, 166), 3), zoom(live, (50, 148, 78, 166), 3)),
         "Electric floor (sentry trap): off / on",
         "Background characters. Live, it crackles yellow for a few seconds: a sentry on it "
         "fries - so does a Centurion. The same idea as the live floor we already have.", w=1060),
    card(pair(zoom(shut, (140, 128, 160, 160), 4), zoom(live, (140, 128, 160, 160), 4)),
         "Power switch: up / down",
         "Background characters in the wall. Shoot it: its lever drops and the electric floor "
         "goes live."),
]
W2 = 1070
board = Image.new("RGB", (W2, 2000), (16, 16, 22))
y = 10
board.paste(cards[0], (10, y)); board.paste(cards[1], (540, y)); y += max(cards[0].height, cards[1].height) + 10
board.paste(cards[2], (10, y)); board.paste(cards[3], (540, y)); y += max(cards[2].height, cards[3].height) + 10
board.paste(cards[4], (10, y)); y += cards[4].height + 10
board.paste(cards[5], (10, y)); y += cards[5].height + 10
board = board.crop((0, 0, W2, y))

def framed(im, title, text):
    lines = textwrap.wrap(text, 110)
    out = Image.new("RGB", (im.width, im.height + 40 + 18 * len(lines)), (24, 24, 32))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.text((10, im.height + 8), title, fill=(240, 240, 240), font=F1)
    d.multiline_text((10, im.height + 32), "\n".join(lines), fill=(190, 190, 200), font=F2, spacing=4)
    return out

framed(shut, "Dominion concepts, batch 2, at the game's real size",
       "The crusher over the high walkway with a sentry under it; a ceiling crawler under that walkway; a hover "
       "probe mid-room; Jake on the floor; the electric floor strip (off), the floor hatch over its pit (shut) "
       "and the power switch in the right wall.").save(os.path.join(OUT, "enemies2_room.png"))
board.save(os.path.join(OUT, "enemies2_board.png"))
print("ok")
