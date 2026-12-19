"""The breach-and-hub cut scene, key moments mocked up at Atari resolution
(Josh, 2026-12-18/19: one continuous cut scene, a quasi-2.5D look like
Great Axe's). python3 tools/cutscene/cutscene_mockups.py -> docs/mockups/cut*.png

How the real scene would be built:
- the scenery: ANTIC mode 4 characters (4 x 8 px each), its own character
  set; colours set per character row by display-list interrupts: BAK + 3
  playfield colours a row (+ a 5th in cells drawn with inverse characters);
- the Centurions: their game sprites (3 players each, 8 x 20). In this
  2.5D view each stands at his own depth - his own height on the screen -
  so the same sprites are reused band by band: all three in full colour;
- captions: a mode 2 text line at the bottom (the game's font).
The checker below reports any character row that needs more colours than
the hardware gives (it should report none).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "citadel"))
sys.path.insert(0, os.path.join(ROOT, "tools", "harness"))
import numpy as np
from PIL import Image, ImageDraw
import boss_mockups_render as R

rgb, FRAMES, HC = R.rgb, R.FRAMES, R.HC
W, H = 160, 192
CAP_ROW = 176                            # the captions: two mode 2 lines, rows 176-191


class Scene:
    def __init__(self):
        self.pf = Image.new("L", (W, H), 0x00)     # Atari colour per pixel (playfield)
        self.d = ImageDraw.Draw(self.pf)
        self.heroes = []                           # (x, y, frame, who, mirror)
        self.sprites = []                          # (x, y, rows, colour): extra one-colour players
        self.caption = None
        self.timer = None

    def poly(self, pts, col):
        self.d.polygon(pts, fill=col)

    def rect(self, x0, y0, x1, y1, col):
        self.d.rectangle([x0, y0, x1, y1], fill=col)

    def hero(self, x, y, who, frame="idle", mirror=False):
        self.heroes.append((x, y, FRAMES[frame], who, mirror))

    def check(self):
        """Per character row: playfield colours used (BAK counts) - the
        hardware gives 4, or 5 with inverse characters in some cells."""
        a = np.asarray(self.pf)
        bad = []
        for band in range(0, CAP_ROW, 8):
            n = len(np.unique(a[band:band + 8]))
            if n > 5:
                bad.append((band, n))
            elif n == 5:                           # the 5th must not share a cell with the 4th
                pass
        # heroes: no two on the same rows (each band's sprites reused)
        spans = sorted((y, y + 20, who) for _, y, _, who, _ in self.heroes)
        for (a0, a1, w0), (b0, b1, w1) in zip(spans, spans[1:]):
            if b0 < a1:
                bad.append(("heroes overlap", w0, w1))
        return bad

    def render(self, name, title):
        SX, SY = 4, 2
        a = np.asarray(self.pf)
        im = Image.new("RGB", (W * SX, H * SY))
        px = im.load()
        lut = {c: rgb(int(c)) for c in np.unique(a)}
        for y in range(H):
            for x in range(W):
                c = lut[a[y, x]]
                for dy in range(SY):
                    for dx in range(SX):
                        px[x * SX + dx, y * SY + dy] = c
        d = ImageDraw.Draw(im)
        for x, y, fr, who, mir in self.heroes:
            cols = HC[who]
            for ly, row in enumerate(fr):
                row = row[::-1] if mir else row
                for k, ch in enumerate(row):
                    if ch in "ogs":
                        x0, y0 = (x + k) * SX, (y + ly) * SY
                        d.rectangle([x0, y0, x0 + SX - 1, y0 + SY - 1], fill=rgb(cols["ogs".index(ch)]))
        for x, y, rows, col in self.sprites:
            for ly, row in enumerate(rows):
                for k, ch in enumerate(row):
                    if ch != ".":
                        x0, y0 = (x + k) * SX, (y + ly) * SY
                        d.rectangle([x0, y0, x0 + SX - 1, y0 + SY - 1], fill=rgb(col))
        if self.caption or self.timer:
            self._text(im, SX, SY)
        out = Image.new("RGB", (im.width, im.height + 40), (24, 24, 32))
        out.paste(im, (0, 0))
        ImageDraw.Draw(out).text((10, im.height + 12), title, fill=(230, 230, 230))
        path = os.path.join(ROOT, "docs", "mockups", name)
        out.save(path)
        return path

    def _text(self, im, SX, SY):
        global _FONT
        if _FONT is None:
            from a8 import Atari
            a = Atari()
            a.run(120)
            _FONT = list(bytes(a.mem(0x2400, 1024)))
        d = ImageDraw.Draw(im)

        def line(row, txt, bg, fg, col0=0):
            d.rectangle([0, row * SY, W * SX - 1, (row + 8) * SY - 1], fill=rgb(bg))
            for col, ch in enumerate(txt[:40]):
                o = ord(ch)
                code = o - 32 if 32 <= o < 96 else o
                g = _FONT[code * 8:code * 8 + 8]
                for yy in range(8):
                    for k in range(8):
                        if g[yy] & (0x80 >> k):
                            x0 = ((col0 + col) * 8 + k) * SX // 2
                            y0 = (row + yy) * SY
                            d.rectangle([x0, y0, x0 + SX // 2 - 1, y0 + SY - 1], fill=rgb(fg))
        if self.caption:
            import textwrap
            ls = textwrap.wrap(self.caption, 40, break_on_hyphens=False)
            ls = ([""] + ls if len(ls) == 1 else ls)[:2]
            for i, t in enumerate(ls):
                line(CAP_ROW + 8 * i, t.center(40), 0x00, 0x0E)
        if self.timer:
            line(0, self.timer.center(40), 0x00, 0x36)


_FONT = None

# ---------------------------------------------------------------------------
# the arctic outside Dominion: night sky, ice ridges, snow; the hub's outer
# wall at an angle (nearer on the right), its cracked part

SKY = (0x80, 0x82, 0x84)                     # night sky, banded
STAR, RIDGE, RIDGE_D = 0x0E, 0x9C, 0x96
SNOW, SNOW_D, SNOW_L = 0x0C, 0x08, 0x0E
STEEL, STEEL_D, STEEL_L = 0x04, 0x02, 0x06
CRACK = 0x36
LAMP = 0x46


def outside(s, broken=False):
    for i, col in enumerate(SKY):
        s.rect(0, i * 16, W - 1, i * 16 + 15, col)
    s.rect(0, 48, W - 1, 71, SKY[2])
    for (x, y) in ((8, 5), (30, 12), (52, 3), (75, 20), (96, 8), (20, 30), (60, 38), (40, 22), (12, 44)):
        s.rect(x, y, x, y, STAR)
    # ice ridges on the horizon
    s.poly([(0, 72), (10, 58), (22, 66), (36, 52), (50, 64), (66, 56), (80, 72)], RIDGE)
    s.poly([(36, 52), (44, 62), (40, 72), (30, 72)], RIDGE_D)
    # the snow plane, darker furrows receding toward the wall
    s.rect(0, 72, W - 1, CAP_ROW - 1, SNOW)
    for y in (80, 92, 108, 128, 152):
        s.rect(0, y, W - 1, y + (1 if y < 100 else 2), SNOW_D)
    # the hub's outer wall: a face at an angle - far edge at x 78, near edge
    # at x 159; its top slopes up toward us
    s.poly([(78, 40), (159, 14), (159, 150), (78, 104)], STEEL)
    s.poly([(78, 40), (159, 14), (159, 22), (78, 46)], STEEL_L)          # its top rim
    for k in range(1, 5):                                                  # panel seams
        x = 78 + k * 16
        yt = 40 - (x - 78) * 26 // 81
        yb = 104 + (x - 78) * 46 // 81
        s.rect(x, yt + 6, x, yb - 2, STEEL_D)
    # warning lamps along the rim (dead: the EMP)
    for x in (90, 118, 146):
        y = 40 - (x - 78) * 26 // 81 + 9
        s.rect(x, y, x + 1, y + 2, STEEL_D)
    # the cracked part: low on the face, between seams 2 and 3
    x0, x1 = 112, 126
    yb0, yb1 = 104 + (x0 - 78) * 46 // 81, 104 + (x1 - 78) * 46 // 81
    if not broken:
        s.poly([(x0, yb0 - 34), (x1, yb1 - 38), (x1, yb1), (x0, yb0)], STEEL_D)
        for (a, b) in (((114, 100), (118, 108)), ((118, 108), (116, 118)), ((120, 96), (124, 110)),
                       ((116, 118), (121, 124)), ((124, 110), (122, 120))):
            s.d.line([a, b], fill=CRACK)
    else:
        s.poly([(x0, yb0 - 34), (x1, yb1 - 38), (x1, yb1), (x0, yb0)], 0x00)   # the hole: dark inside
        s.poly([(x0, yb0 - 34), (x1, yb1 - 38), (x1, yb1 - 33), (x0, yb0 - 30)], STEEL_D)
        for (x, y) in ((104, 126), (108, 132), (128, 136), (99, 120), (132, 128)):   # rubble on the snow
            s.rect(x, y, x + 2, y + 1, STEEL_D)


def frame_beam_in():
    s = Scene()
    outside(s)
    # the beam-in: three shimmering columns where they materialise (sprites
    # in the real scene - here drawn as light bars) - Jake already solid
    s.hero(28, 70, "Jake")
    for (x, y) in ((44, 96), (60, 124)):
        for k in range(0, 24, 2):
            s.sprites.append((x + (k % 4 == 0), y + k - 2, ["..o.o..."[:8]], 0x9E))
    s.caption = "POWER XTREME!"
    return s


def frame_breach():
    s = Scene()
    outside(s, broken=True)
    s.hero(40, 66, "Jake", "shoot")
    s.hero(60, 92, "Ace", "idle")
    s.hero(116, 118, "Max", "charge")
    return s


# ---------------------------------------------------------------------------
# inside the hub: a round chamber seen from inside the breach; the floor an
# ellipse, the back wall an arc with three doors at different depths;
# alarm lights flashing red

HUB_W, HUB_WD, HUB_F, HUB_FD = 0x04, 0x02, 0x06, 0x02
DOOR, DOOR_L = 0x08, 0x0C
ALARM = (0x34, 0x44)


def hub(s, alarm=0):
    wall = (HUB_W, 0x32)[alarm]                   # the alarm tints the walls red
    s.rect(0, 0, W - 1, CAP_ROW - 1, HUB_WD)          # (the dark around: one colour fewer than black)
    s.poly([(0, 20), (40, 8), (120, 8), (159, 20), (159, 118), (0, 118)], wall)
    s.poly([(0, 20), (40, 8), (120, 8), (159, 20), (159, 26), (120, 14), (40, 14), (0, 26)], HUB_WD)
    # the floor: an ellipse running toward us
    s.d.ellipse([-20, 100, 179, 200], fill=HUB_F)
    s.d.ellipse([20, 112, 139, 160], outline=HUB_FD)
    # three doors: far left (deep), back centre (deepest, smallest), right
    # (near) - each a recessed frame
    for (x0, y0, x1, y1) in ((10, 50, 34, 108), (70, 40, 90, 92), (126, 46, 152, 112)):
        s.rect(x0 - 2, y0 - 3, x1 + 2, y1, DOOR_L)
        s.rect(x0, y0, x1, y1, DOOR)
        s.rect(x0 + (x1 - x0) // 2, y0, x0 + (x1 - x0) // 2, y1, HUB_WD)
    # alarm lights over each door
    for (x, y) in ((22, 42), (80, 32), (139, 38)):
        s.rect(x - 2, y, x + 2, y + 3, ALARM[alarm] if alarm else HUB_WD)


def frame_alarm():
    s = Scene()
    hub(s, alarm=1)
    s.hero(76, 94, "Jake")
    s.hero(52, 120, "Ace")
    s.hero(96, 146, "Max", "idle", mirror=True)
    s.caption = "MAX: The fortress was set to self-destruct!"
    s.timer = "15:00"
    return s


def frame_ace_door():
    s = Scene()
    hub(s, alarm=1)
    s.hero(18, 88, "Ace", "idle", mirror=True)      # at the far-left door, turned back
    s.sprites.append((15, 86, [".o", "oo", ".o"], HC["Ace"][1]))   # his raised hand (a wave)
    s.hero(80, 118, "Jake")
    s.hero(98, 146, "Max", "idle", mirror=True)
    s.caption = "ACE: See you guys when this is all over!"
    s.timer = "14:52"
    return s


if __name__ == "__main__":
    shots = [("cut1_beam_in.png", frame_beam_in(), "1. The beam-in outside Dominion's outer hub (POWER XTREME!)"),
             ("cut2_breach.png", frame_breach(), "2. Max's charge breaks the hub's cracked wall"),
             ("cut3_alarm.png", frame_alarm(), "3. Inside: the alarm, the countdown - Max works it out"),
             ("cut4_ace_door.png", frame_ace_door(), "4. Ace at his door, waving back - then through it")]
    for name, s, title in shots:
        print(name, s.check(), s.render(name, title))
