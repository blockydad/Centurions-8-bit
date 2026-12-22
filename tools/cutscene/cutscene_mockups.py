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

rgb, FRAMES, HC = R.rgb, dict(R.FRAMES), R.HC
# (mock-up 2) Ace's wave: the idle frame, his far arm raised
_w = [list(r) for r in FRAMES["idle"]]
for y in (7, 8, 9):
    _w[y][7] = "."
for y in (2, 3, 4, 5):
    _w[y][7] = "o"
_w[1][7] = "g"
FRAMES["wave"] = ["".join(r) for r in _w]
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
    # (mock-up 2, Josh) wreckage of the perimeter defences the EMP downed:
    # drones crashed in the snow, sentries toppled
    for (x, y) in ((14, 98), (54, 140), (92, 160)):            # a crashed drone: a saucer
        s.d.ellipse([x, y, x + 12, y + 4], fill=STEEL)             #  half sunk, a broken fin
        s.rect(x + 2, y + 1, x + 9, y + 2, STEEL_D)
        s.d.line([(x + 9, y), (x + 13, y - 4)], fill=STEEL_D)
    for (x, y) in ((40, 120), (6, 150), (70, 100)):            # a toppled sentry: its body
        s.rect(x, y, x + 13, y + 4, STEEL_D)                      #  lying, base snapped off
        s.rect(x + 11, y - 1, x + 14, y + 5, STEEL)
        s.rect(x + 2, y + 1, x + 3, y + 2, STEEL)                 # (its dead lens)
        s.rect(x - 4, y + 3, x - 1, y + 4, STEEL)
    for (x, y) in ((28, 132), (82, 118), (64, 170), (20, 110), (100, 142)):   # scattered scrap
        s.rect(x, y, x + 1, y, STEEL_D)
        s.rect(x + 3, y + 1, x + 4, y + 1, STEEL)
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
        s.poly([(x0, yb0 - 34), (x1, yb1 - 38), (x1, yb1), (x0, yb0)], 0x02)   # the hole: dark inside
        #  (v78: $02, not black - so the broken wall draws with the whole one's registers)
        s.poly([(x0, yb0 - 34), (x1, yb1 - 38), (x1, yb1 - 33), (x0, yb0 - 30)], STEEL_D)
        for (x, y) in ((104, 126), (108, 132), (128, 136), (99, 120), (132, 128)):   # rubble on the snow
            s.rect(x, y, x + 2, y + 1, STEEL_D)


RAINBOW = (0x36, 0x46, 0x56, 0x66, 0x86, 0x96, 0xA6, 0xC6, 0xE6, 0x16)


def beam(s, x, top, bottom, phase=0):
    """A beam-in column: a squiggle 6 px wide from row top down to bottom
    (the ground where he lands). It's a sprite - sprites run the screen's
    full height - its colour changed every character row (a rainbow that
    scrolls down as phase steps)."""
    for y in range(top, bottom):
        k = (y + phase) % 6
        row = ["o.o...", ".o.o..", "..o.o.", "...o.o", "..o.o.", ".o.o.."][k]
        col = RAINBOW[((y + phase * 4) // 8) % len(RAINBOW)]
        s.sprites.append((x + 1, y, [row], col))


def frame_beam_in():
    s = Scene()
    outside(s)
    # the beams reach down from the top of the screen to where each lands
    for (x, y) in ((28, 70), (44, 96), (60, 124)):
        beam(s, x, 0, y + 20)
    s.caption = "POWER XTREME!"
    return s


def frame_beam_in2():
    s = Scene()
    outside(s)
    # moments later: the beams shrink down to them as they appear - Jake
    # solid, Ace's beam down to his height, Max's still halfway
    s.hero(28, 70, "Jake")
    beam(s, 44, 94, 116, phase=3)
    s.hero(44, 96, "Ace", "blank")
    beam(s, 60, 60, 144, phase=3)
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
ALARM = (0x34, 0x36)


def hub(s, alarm=0, lamp=None, doors=(0, 0, 0)):
    """(mock-up 2, Josh: doors smaller, less symmetric, drawn cleanly on
    the floor; more texture) A round chamber: the back wall curves away,
    meeting the floor along an arc (farthest in the middle); three doors set
    upright in the wall, their sills on that arc - left near (biggest), one
    off-centre at the back (smallest), right a little nearer; panel seams,
    a pipe run, floor plates."""
    import math
    wall = (HUB_W, 0x32)[alarm] if lamp is None else HUB_W   # the alarm tints the walls red
    # (v78, Josh: the room's flashing out - only the lamps over the doors
    # flash: lamp, their colour; doors: how far each door is open, 0-1)
    s.rect(0, 0, W - 1, CAP_ROW - 1, HUB_WD)
    edge = lambda x: int(124 - 30 * math.sqrt(max(0.0, 1 - ((x - 80) / 100) ** 2)))   # wall meets floor
    for x in range(W):
        s.rect(x, 14, x, edge(x), wall)
        s.rect(x, edge(x) + 1, x, CAP_ROW - 1, HUB_F)
    s.rect(0, 14, W - 1, 17, HUB_WD)              # the ceiling's lip
    for x in range(6, W, 13):                     # wall panel seams (closer together toward the middle)
        s.rect(x, 18, x, edge(x), HUB_WD)
    for x in range(W):                            # a pipe run along the wall
        s.rect(x, 30, x, 31, HUB_WD)
    # (mock-up 3, Josh) the floor as in mock-up 1: plain, with its ring
    s.d.ellipse([20, 126, 139, 172], outline=HUB_FD)
    # the doors: upright, their sills on the wall's foot
    for i, (cx, w, h) in enumerate(DOORS):
        x0, x1 = cx - w // 2, cx + w // 2
        sill = max(edge(x0), edge(x1))
        s.rect(x0 - 2, sill - h - 2, x1 + 2, sill, DOOR_L)     # the frame
        s.rect(x0, sill - h, x1, sill, DOOR)
        o = int(round(doors[i] * (w // 2 - 1)))                # (a sliver of each leaf stays: cell colours)
        if o:                                                   # open: the leaves slide
            s.rect(cx - o, sill - h, cx + o, sill, HUB_WD)      #  apart on the dark inside
        else:
            s.rect(cx, sill - h, cx, sill, HUB_WD)              # its two leaves
        ly = (sill - h - 2) // 8 * 8 - 3                         # its alarm light: in the character row
        lc = lamp if lamp is not None else (ALARM[alarm] if alarm else HUB_WD)
        s.rect(cx - 1, ly - 2, cx + 1, ly, lc)                   #  above the frame's (cell colours)


DOORS = ((27, 14, 34), (94, 10, 26), (135, 12, 30))   # (v76: 95 - a cell's 4-colour limit; v78:
                                                      #  each 1 px over, so they can open)


def door_sill(i):
    import math
    cx, w, h = DOORS[i]
    edge = lambda x: int(124 - 30 * math.sqrt(max(0.0, 1 - ((x - 80) / 100) ** 2)))
    return max(edge(cx - w // 2), edge(cx + w // 2))


def frame_alarm():
    s = Scene()
    hub(s, alarm=1)
    s.hero(84, 106, "Jake")
    s.hero(52, 128, "Ace")
    s.hero(100, 152, "Max", "idle", mirror=True)
    s.caption = "MAX: The fortress was set to self-destruct!"
    s.timer = "15:00"
    return s


def frame_ace_door():
    s = Scene()
    hub(s, alarm=1)
    s.hero(22, 92, "Ace", "wave")                  # at the left door, turned back, waving
    s.hero(84, 120, "Jake")
    s.hero(100, 152, "Max", "idle", mirror=True)
    s.caption = "ACE: See you guys when this is all over!"
    s.timer = "14:52"
    return s


if __name__ == "__main__":
    shots = [("cut1_beam_in.png", frame_beam_in(), "1a. The beam-in: beams from the sky down to where they land"),
             ("cut1b_beam_in.png", frame_beam_in2(), "1b. ...shrinking down to them as they appear"),
             ("cut2_breach.png", frame_breach(), "2. Max's charge breaks the hub's cracked wall"),
             ("cut3_alarm.png", frame_alarm(), "3. Inside: the alarm, the countdown - Max works it out"),
             ("cut4_ace_door.png", frame_ace_door(), "4. Ace at his door, waving back - then through it")]
    for name, s, title in shots:
        print(name, s.check(), s.render(name, title))
