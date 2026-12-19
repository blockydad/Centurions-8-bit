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
    "bg":      ((12, 12, 24), None, "pf"),         # the comm screen's interior: BAK
    "panel":   ((60, 80, 140), None, "pf"),        # consoles behind her: BAK too
    "panel2":  ((150, 175, 210), None, "pf"),      #  (kept plain, so she stands out)
    "consolo": ((230, 120, 50), None, "pf"),
    "consolp": ((200, 70, 80), None, "pf"),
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
BAK = 0x80                             # dark navy: background and line work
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
    role[(role == "eye") & ((xx < 14) | (xx > 46) | (yy < 30) | (yy > 52))] = "bg"
    role[(role == "lips") & ((xx < 14) | (xx > 46) | (yy < 40) | (yy > 75))] = "bg"   # (console pink)
    role[np.isin(role, ["hair", "hairdk"]) & (xx > 58) & (yy > 28) & upper] = "bg"   # (the orange console)
    return role


def layout():
    """The whole screen: per row (192) and pixel (160) an Atari colour.
    Per character row (8 rows, a display-list interrupt between): BAK, the
    frame's light blue and two more playfield colours - plus a third in
    cells drawn with inverse characters (PF3 in place of the second)."""
    role = portrait()
    scr = np.full((192, 160), BAK, int)            # the Sky Vault wall behind: BAK too
    sprite = {}                                    # (y, x) -> colour, drawn over
    FX0, FY0 = 44, 10                              # the portrait's top-left
    scr[FY0 - 6:FY0 + PH + 6, FX0 - 4:FX0 + PW + 4] = FRAME
    scr[FY0:FY0 + PH, FX0:FX0 + PW] = BAK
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
        extra = [v for v, n in sorted(zip(vals, cnt), key=lambda t: -t[1]) if v not in (BAK, FRAME)]
        A, B, C = (extra + [None, None, None])[:3]
        base = [v for v in (BAK, FRAME, A) if v is not None]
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


def render(scr, sprite, text_lines, name):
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
    # the text window: mode 2, 40 columns of 8 hi-res px (2 image px each)
    from a8 import Atari
    a = Atari()
    a.run(120)
    font = list(bytes(a.mem(0x2400, 1024)))
    TBG, TFG = rgb(0x90), rgb(0x0E)
    ty0 = 136
    d = ImageDraw.Draw(im)
    d.rectangle([0, ty0 * 2, 160 * S - 1, 192 * 2 - 1], fill=TBG)
    for ln, txt in enumerate(text_lines):
        for col, ch in enumerate(txt[:40]):
            o = ord(ch)
            code = o - 32 if 32 <= o < 96 else o
            g = font[code * 8:code * 8 + 8]
            for yy in range(8):
                for k in range(8):
                    if g[yy] & (0x80 >> k):
                        x0 = (col * 8 + k) * 2
                        y0 = (ty0 + ln * 8 + yy) * 2
                        d.rectangle([x0, y0, x0 + 1, y0 + 1], fill=TFG)
    out = os.path.join(ROOT, "docs", "mockups", name)
    im.save(out)
    return out


if __name__ == "__main__":
    scr, sprite, report = layout()
    print("cells with a colour folded to fit:", report)
    page1 = ["CRYSTAL KANE - SKY VAULT",
             "",
             "Alright boys, you've neutralized every",
             "attack Doc Terror has launched so far.",
             "But we can't settle for neutralization.",
             "It turns out a doom drone that was_"]
    print(render(scr, sprite, page1, "brief1_portrait.png"))
