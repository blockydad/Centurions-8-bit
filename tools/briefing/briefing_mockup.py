"""The Dominion Descent briefing screen, mocked up at Atari resolution (Josh,
2026-12-19): Crystal Kane on a Sky Vault comm screen, the briefing text
typed below. python3 tools/briefing/briefing_mockup.py -> docs/mockups/brief*.png
Needs build/citadel.car (the text font is read from the running cartridge).

How the real screen would be built:
- the portrait: ANTIC mode 4 characters (4 px x 8 rows each), one colour
  set per character row (display-list interrupts change the colours down
  the screen): background (BAK) + 3 playfield colours per row, one of them
  the comm screen's light-blue frame;
- her eyes and lips: two sprites (players) over the portrait, in their own
  colours - so the mouth can move smoothly (frames swapped while she
  talks);
- the text: ANTIC mode 2 (40 x 8 px characters), the game's font.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "citadel"))
sys.path.insert(0, os.path.join(ROOT, "tools", "harness"))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from boss_mockups_render import rgb

PAL = np.array([rgb(c) for c in range(0, 256, 2)])


def atari(c):
    """Nearest Atari colour value to an (r, g, b)."""
    return int(((PAL - np.array(c)) ** 2).sum(1).argmin()) * 2


# --- the portrait: roles traced from the reference -------------------------
REF = os.path.join(ROOT, "docs", "reference", "crystal_kane_3.png")
CROP = (500, 50, 1180, 720)            # her head and shoulders
PW, PH = 72, 112                       # portrait size: px x rows (2:1 pixels)
# role: (reference colour it's matched by, Atari colour, layer)
ROLES = {
    "bg":      ((12, 12, 24), 0x80, "pf"),         # the comm screen's interior: navy
    "panel":   ((60, 80, 140), 0x80, "pf"),        # consoles behind her: BAK too
    "panel2":  ((150, 175, 210), 0x80, "pf"),      #  (kept plain, so she stands out)
    "consolo": ((230, 120, 50), 0x80, "pf"),
    "consolp": ((200, 70, 80), 0x80, "pf"),
    "outline": ((40, 20, 20), None, "pf"),         # line work: BAK (dark)
    "skin":    ((235, 200, 160), 0x2C, "pf"),
    "hair":    ((200, 80, 35), 0x24, "pf"),       # auburn (this palette has no
    "hairdk":  ((140, 50, 25), 0x22, "pf"),       #  brighter orange-red)
    "uniform": ((70, 70, 140), 0x84, "pf"),
    "armour":  ((205, 205, 215), 0x0C, "pf"),
    "armsh":   ((150, 150, 170), 0x08, "pf"),
    "eye":     ((110, 110, 190), 0x88, "eyes"),    # sprite 1
    "lips":    ((215, 75, 85), 0x36, "lips"),      # sprite 2
}
BAK = 0x00                             # (mock-up 2, Josh) black: the background around the
                                       #  screen, and line work
NAVY = 0x80                            # the comm screen's interior (a playfield colour)
FRAME = 0x98                           # the comm screen's light-blue frame


def portrait():
    src = Image.open(REF).convert("RGB").crop(CROP)
    # each Atari pixel: the average of its area in the reference
    small = np.asarray(src.resize((PW, PH), Image.BOX)).astype(int)
    names = list(ROLES)
    refc = np.array([ROLES[n][0] for n in names])
    d = ((small[:, :, None, :] - refc[None, None]) ** 2).sum(3)
    role = np.array(names)[d.argmin(2)]
    # keep the background plain: above her shoulders (row 78) only hair and
    # her face count - skin only over her face (x 14-46); the consoles' light
    # lines and greys there go to the background; the top rows are the
    # reference's own monitor edge
    yy, xx = np.mgrid[:PH, :PW]
    upper = yy < 78
    role[upper & np.isin(role, ["armour", "armsh", "uniform", "panel2", "eye"]) & ((xx < 14) | (xx > 46))] = "bg"
    role[upper & (role == "skin") & ((xx < 12) | (xx > 48))] = "bg"
    role[yy < 4] = "bg"
    face = (xx >= 14) & (xx <= 46) & (yy >= 40) & (yy <= 75)
    role[face & (role == "consolp")] = "lips"             # (her lips match the console pink)
    role[(xx >= 12) & (xx <= 48) & upper & (role == "armsh")] = "skin"   # (grey specks on her face)
    role[upper & (role == "outline") & ((xx > 48) | (xx < 10))] = "bg"    # (console edges)
    role[(role == "outline") & (yy >= 78) & (xx >= 38) & (xx <= 60)] = "hairdk"   # (her hair's shadow)
    role[(role == "eye") & ((xx < 14) | (xx > 46) | (yy < 30) | (yy > 52))] = "bg"
    role[(role == "lips") & ((xx < 14) | (xx > 46) | (yy < 40) | (yy > 75))] = "bg"   # (console pink)
    role[np.isin(role, ["hair", "hairdk"]) & (xx > 58) & (yy > 28) & upper] = "bg"   # (the orange console)
    return clean(role)


def clean(role):
    """(mock-up 2, Josh: pixel clean-up) The hair: one piece (stray bits
    dropped), its outline smoothed, and a clean contour down the right side
    of her head (the rightmost hair per row smoothed over 7 rows). Then
    single stray pixels anywhere take their neighbours' colour."""
    from scipy import ndimage as nd
    yy, xx = np.mgrid[:PH, :PW]
    hair = np.isin(role, ["hair", "hairdk"])
    lab, n = nd.label(hair)
    if n:
        big = np.argmax(nd.sum(hair, lab, range(1, n + 1))) + 1
        role[hair & (lab != big)] = "bg"
    hair = np.isin(role, ["hair", "hairdk"])
    sm = nd.binary_closing(nd.binary_opening(hair, np.ones((3, 2))), np.ones((3, 3)))
    # the right edge, row by row, smoothed
    right = np.array([np.nonzero(sm[y])[0].max() if sm[y].any() else -1 for y in range(PH)])
    rs = right.copy()
    for y in range(PH):
        win = right[max(0, y - 3):y + 4]
        win = win[win >= 0]
        if len(win):
            rs[y] = int(np.median(win))
    for y in range(PH):
        for x in range(PW):
            if sm[y, x] and x > rs[y]:
                sm[y, x] = False
    role[hair & ~sm] = "bg"
    grow = sm & ~hair & (role == "bg")
    role[grow] = "hair"
    # (mock-up 3, Josh's marked spots) hand fixes:
    yy, xx = np.mgrid[:PH, :PW]
    role[(yy <= 8) & (xx >= 34) & (xx <= 54) & ~np.isin(role, ["hair", "hairdk"])] = "bg"   # the streak above her hair
    role[(yy <= 7) & (xx >= 36)] = "bg"
    role[(yy <= 8) & (xx >= 18) & (xx <= 42) & ~np.isin(role, ["hair", "hairdk"])] = "bg"   # (v72, Josh: blue streaks on her head)
    # her left cheek (Josh: smooth the whole contour - it bulged): one
    # straight edge from the temple (row 46, x 15) to the jaw (row 72, x 21)
    for y in range(46, 73):
        xe = 15 + (y - 46) * 6 / 26
        for x in range(8, 26):
            if x < xe:
                role[y, x] = "bg"
            elif x < xe + 3 and role[y, x] in ("bg", "outline", "panel", "panel2", "eye", "armsh", "uniform"):
                role[y, x] = "skin"
    role[(xx > 51) & (yy >= 34) & (yy <= 78) & np.isin(role, ["hair", "hairdk"])] = "bg"   # the hair block sticking out
    specks = (yy >= 74) & (yy <= 83) & (xx >= 57) & (xx <= 72)                 # specks on her shoulders' top
    role[specks & ~np.isin(role, ["armour", "hair", "hairdk"])] = "bg"
    # (v73, Josh) her neck and shoulders redrawn, the same on both sides of
    # her neck (the trace was lopsided: odd blocks and hard right angles on
    # her right, a straight blue edge at the base of her neck): a high
    # collar curving down to the neck, a light seam down the middle, the
    # uniform's chest, and white shoulder pads with a grey rim, under a
    # shoulder line that slopes away from the neck
    C = 27                                      # (her neck's middle column)
    for y in range(76, PH):
        for x in range(PW):
            d = abs(x - C)
            r = role[y, x]
            if y < 84 and r in ("skin", "outline", "lips") and d > 2:
                continue                        # (her chin and jaw)
            ctop = 83 - (min(d, 6) ** 2) / 12   # the collar's top: low at the neck
            if d < 15:                          # the shoulders' top: down from the
                stop = 85 + (d - 6) * 0.65      #  collar, then up over a round pad
            else:
                stop = 87 + 5 * ((d - 25) / 10) ** 2
            vee = 6 + (y - 86) * 0.55           # (piping: a V down the chest)
            if d <= 2 and y < ctop:
                new = "skin"                    # her neck
            elif d <= 6 and y < ctop + 1:
                new = "outline"                 # the collar's edge
            elif d <= 6 and y < 86:
                new = "uniform"                 # the collar
            elif y < stop:
                new = "bg"
            elif y < stop + 1:
                new = "outline"                 # (the shoulder line)
            elif d >= 15:                       # the pads:
                if d < 17:
                    new = "armsh"               #  a grey rim inside,
                elif abs(y - (stop + 11)) < 0.5:
                    new = "outline"             #  a seam across,
                elif y > stop + 11:
                    new = "armsh"               #  shaded below it,
                else:
                    new = "armour"              #  white above
            elif d == 0 and y >= 86:
                new = "armsh"                   # the seam down the middle
            elif abs(d - vee) < 0.6 and y <= 100:
                new = "armsh"                   # the V
            elif 100 <= y <= 101 and d >= 4:
                new = "armsh"                   # a strap across the chest
            else:
                new = "uniform"
            role[y, x] = new
    # (v72, Josh) her hair's swept end: it ran down over her suit, where its
    # band has no register left for brown, so it came out in the suit's
    # colours - now it narrows to a curved point over her shoulder (the
    # right edge holding, then curling in; the left edge drawing in
    # faster), the suit under it. The tip ends in row 87: the band below
    # (rows 88-95) has its three colours taken by the suit
    Y0T, YT, XT = 74, 87, 45
    for y in range(Y0T, PH):
        t = min(1.0, (y - Y0T) / (YT - Y0T))
        left = 37 + (XT - 37) * t ** 1.3
        right = 51 - (51 - XT) * t ** 2.2
        for x in range(30, 56):
            if y <= YT and left <= x <= right:
                if role[y, x] not in ("hair", "hairdk"):
                    role[y, x] = "hair"
                if x == int(np.ceil(left)) or x == int(right):
                    role[y, x] = "hairdk"           # (its edge)
            elif role[y, x] in ("hair", "hairdk"):
                role[y, x] = "uniform" if x < left else "armsh"
    # single stray pixels: take the commonest neighbour's role
    out = role.copy()
    for y in range(1, PH - 1):
        for x in range(1, PW - 1):
            nb = list(role[y - 1:y + 2, x - 1:x + 2].ravel())
            me = nb.pop(4)
            if role[y, x] in ("eye", "lips"):
                continue
            if nb.count(me) == 0:
                out[y, x] = max(set(nb), key=nb.count)
    return out


def layout():
    """The whole screen: per row (192) and pixel (160) an Atari colour.
    Per character row (8 rows, a display-list interrupt between): BAK, the
    frame's light blue and two more playfield colours - plus a third in
    cells drawn with inverse characters (PF3 in place of the second)."""
    role = portrait()
    scr = np.full((192, 160), BAK, int)            # black all round (mock-up 2)
    sprite = {}                                    # (y, x) -> colour, drawn over
    FX0, FY0 = 44, 10                              # the portrait's top-left
    # the frame: its top and bottom bars playfield (rows of their own); its
    # sides two missiles (double width, 4 px), in the frame's colour - so on
    # the portrait's rows the frame costs no playfield colour
    scr[FY0 - 6:FY0, FX0 - 4:FX0 + PW + 4] = FRAME
    scr[FY0 + PH:FY0 + PH + 6, FX0 - 4:FX0 + PW + 4] = FRAME
    for y in range(FY0, FY0 + PH):
        for x in list(range(FX0 - 4, FX0)) + list(range(FX0 + PW, FX0 + PW + 4)):
            sprite[(y, x)] = FRAME
    for y in range(PH):
        for x in range(PW):
            r = role[y, x]
            c, layer = ROLES[r][1], ROLES[r][2]
            if layer == "pf":
                scr[FY0 + y, FX0 + x] = BAK if c is None else c
            else:
                scr[FY0 + y, FX0 + x] = 0x2C                     # skin under the sprite
                sprite[(FY0 + y, FX0 + x)] = c
    report = 0
    # (the frame's light blue is no stand-in for a face or hair colour)
    near = lambda v, opts: min([o for o in opts if o != FRAME] or opts,
                               key=lambda a: ((np.array(rgb(a)) - rgb(v)) ** 2).sum())
    for band in range(0, 136, 8):
        rows = scr[band:band + 8]
        vals, cnt = np.unique(rows[:, FX0:FX0 + PW], return_counts=True)
        extra = [v for v, n in sorted(zip(vals, cnt), key=lambda t: -t[1]) if v not in (BAK, FRAME, NAVY)]
        A, B, C = (extra + [None, None, None])[:3]
        base = [v for v in (BAK, NAVY, A) if v is not None]
        if FRAME in vals:                              # the frame's top / bottom bar rows
            base.append(FRAME)
        for cx in range(0, 160, 4):                # each character cell
            cell = rows[:, cx:cx + 4]
            have = set(np.unique(cell)) - set(base)
            # a cell holds B or C (inverse), not both: the cell's commoner one
            two = [v for v in (B, C) if v is not None]
            if two:
                best = max(two, key=lambda v: (cell == v).sum())
            ok = base + ([best] if two else [])
            for v in have:
                if v not in ok:
                    cell[cell == v] = near(v, ok)
                    report += 1
    return scr, sprite, report


def render(scr, sprite, text_lines, name, big=False):
    """big=False: ANTIC mode 2 - 40 columns, mixed case; on a black
    background its letters can only be white/grey (in that mode the
    letters take their hue from the background colour). big=True: mode 6 -
    20 columns, capitals only, any of four colours on black: here the
    frame's light blue."""
    S = 4                                          # image px per Atari pixel width
    im = Image.new("RGB", (160 * S, 192 * 2))
    px = im.load()
    for y in range(192):
        for x in range(160):
            c = sprite.get((y, x), scr[y, x])
            r, g, b = rgb(c)
            for dy in range(2):
                for dx in range(S):
                    px[x * S + dx, y * 2 + dy] = (r, g, b)
    from a8 import Atari
    a = Atari()
    a.run(120)
    font = list(bytes(a.mem(0x2400, 1024)))
    TFG = rgb(FRAME) if big else rgb(0x0C)
    ty0 = 138
    d = ImageDraw.Draw(im)
    cw = 2 * (2 if big else 1)                     # image px per font pixel (width)
    for ln, txt in enumerate(text_lines):
        for col, ch in enumerate(txt[:20 if big else 40]):
            o = ord(ch)
            code = o - 32 if 32 <= o < 96 else o
            g = font[code * 8:code * 8 + 8]
            for yy in range(8):
                for k in range(8):
                    if g[yy] & (0x80 >> k):
                        x0 = (col * 8 + k) * cw
                        y0 = (ty0 + ln * 8 + yy) * 2
                        d.rectangle([x0, y0, x0 + cw - 1, y0 + 1], fill=TFG)
    out = os.path.join(ROOT, "docs", "mockups", name)
    im.save(out)
    return out


if __name__ == "__main__":
    scr, sprite, report = layout()
    print("cells with a colour folded to fit:", report)
    small = ["SKY VAULT: MISSION BRIEFING",
             "",
             "Alright boys, Crystal here. You've",
             "neutralized every attack Doc Terror has",
             "launched so far. But we can't settle for",
             "neutralization. It turns out a doom_"]
    print(render(scr, sprite, small, "brief2_small_text.png"))
    big = ["SKY VAULT:",
           "MISSION BRIEFING",
           "",
           "ALRIGHT BOYS,",
           "CRYSTAL HERE. YOU'VE",
           "NEUTRALIZED EVERY_"]
    print(render(scr, sprite, big, "brief2_big_text.png", big=True))
