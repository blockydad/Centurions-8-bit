"""Status-line mock-ups for the Centurions' energy meters (Josh,
2026-12-12): python3 tools/citadel/status_mockups.py writes
docs/mockups/status*.png. Needs build/citadel.car (the font is read
from the running cartridge: the OS font with the game's icons).

Mode 2 (hi-res text, 40 x 8 px characters): a text pixel takes the text
colour's brightness (PF1, $0C) and the hue of whatever is beneath it -
the background (PF2, deep blue $90) or a sprite placed under it by the
status line's display-list interrupt (that is how the hearts are red and
the shields yellow today)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "tools", "harness"))
from PIL import Image, ImageDraw, ImageFont
from boss_mockups_render import rgb
from a8 import Atari

a = Atari(); a.run(200)
FONT = list(bytes(a.mem(0x2400, 1024)))
LIVE = list(a.mem(0x3000, 40))            # today's status line, from the cartridge

BG, FG = 0x90, 0x0C
HEART, SHIELD = 0x40, 0x1E
HERO = {"JAKE": 0x2A, "ACE": 0x88, "MAX": 0xC6}
PX, LY = 3, 4                             # hi-res pixel -> image (wide 3, tall 4)

def code(ch):
    o = ord(ch)
    return o - 32 if 32 <= o < 96 else o

def glyph(c):
    if c & 0x7F in EXTRA: g = EXTRA[c & 0x7F]
    else: g = FONT[(c & 0x7F) * 8:(c & 0x7F) * 8 + 8]
    return [b ^ 0xFF for b in g] if c & 0x80 else g

EXTRA = {}                                 # new characters (the bars)
_next = [100]
def bar_glyph(n, upc, ppu, gap=False, tick=False, end=False):
    """One bar character, n of its upc units full (ppu pixels each): an
    outline (top and bottom lines) for the whole track, filled where full;
    gap: its left pixel left out (space after a name); tick: a full-height
    line on its left edge (the normal maximum)."""
    full = (0xFF << (8 - n * ppu)) & 0xFF
    rows = [0, 0xFF, full, full, full, full, 0xFF, 0]
    if gap: rows = [r & 0x7F for r in rows]
    if tick: rows = [0x80] + [r | 0x80 for r in rows[1:7]] + [0x80]
    if end: rows = rows[:1] + [r | 0x01 for r in rows[1:7]] + rows[7:]
    for c, g in EXTRA.items():
        if g == rows: return c
    c = _next[0]; _next[0] += 1
    EXTRA[c] = rows
    return c

def line(codes, hues):
    """codes: 40 character codes; hues: per character, the hue beneath
    (None = the background's)."""
    im = Image.new("RGB", (320 * PX, 8 * LY))
    d = ImageDraw.Draw(im)
    for x, c in enumerate(codes):
        g = glyph(c)
        under = hues[x] if hues[x] is not None else BG
        on = (under & 0xF0) | (FG & 0x0F)
        for y, b in enumerate(g):
            for k in range(8):
                col = on if b & (0x80 >> k) else BG
                x0, y0 = (x * 8 + k) * PX, y * LY
                d.rectangle([x0, y0, x0 + PX - 1, y0 + LY - 1], fill=rgb(col))
    return im

def icons(codes, shields=False):
    """The hearts' hue (red, players under them). The shields are in the
    text's light blue in the game since v52; shields=True would tint them
    yellow (the first status mock-ups did, wrongly)."""
    h = [None] * 40
    for i, c in enumerate(codes):
        if c & 0x7F == 64: h[i] = HEART
        if c & 0x7F == 66 and shields: h[i] = SHIELD
    return h

def text(s, active="JAKE"):
    out = [code(ch) for ch in s]
    i = s.index(active)
    for k in range(i, i + len(active)): out[k] |= 0x80
    return out

# energy per hero in the mock-ups: full (8), hurt (3), padded by cells (11)
STATE = {"JAKE": 8, "ACE": 3, "MAX": 11}
NORMAL, MAXPAD = 8, 12

# --- A: one line - a short bar after each name (3 characters: 4 units
# each at 2 px; 8 normal + up to 4 more from energy cells, past a tick) ---
def bar3(n):
    return [bar_glyph(min(4, max(0, n - 4 * k)), 4, 2, gap=(k == 0), tick=(k == 2), end=(k == 2)) for k in range(3)]
def optA(colour=False):
    s = "H14:58 JAKE___L5S3 ACE___L5S3 MAX___L5S3"
    assert len(s) == 40
    codes = text(s); codes[0] = 65
    for i, ch in enumerate(s):
        if ch == "L": codes[i] = 64
        if ch == "S": codes[i] = 66
    hues = icons(codes)
    for name in HERO:
        i = s.index(name) + len(name)
        codes[i:i + 3] = bar3(STATE[name])
        if colour:
            for k in range(3): hues[i + k] = HERO[name]
    return [line(codes, hues)]

# --- B: two lines - today's line as it is, and a second line of long
# bars under each hero (12 units at 4 px: 6 characters, the tick at 8) ---
def optB(colour=True, shields=False):
    s = "H14:58  JAKE L5 S3  ACE L5 S3  MAX L5 S3"
    codes = text(s); codes[0] = 65
    for i, ch in enumerate(s):
        if ch == "L": codes[i] = 64
        if ch == "S": codes[i] = 66
    top = line(codes, icons(codes, shields))
    c2, h2 = [0] * 40, [None] * 40
    for name in HERO:
        i = s.index(name)
        n = STATE[name]
        cells = [bar_glyph(min(2, max(0, n - 2 * k)), 2, 4, tick=(k == 4), end=(k == 5)) for k in range(6)]
        c2[i:i + 6] = cells
        c2[i + 6] = 0
        if colour:
            for k in range(6): h2[i + k] = HERO[name]
    bot = line(c2, h2)
    return [top, bot]

def sheet(name, title, sub, lines, extra_gap=0):
    pad_top = 10
    h = sum(l.height for l in lines) + 2 * pad_top
    strip = Image.new("RGB", (lines[0].width + 40, h), rgb(0x00))
    y = pad_top
    for l in lines:
        strip.paste(l, (20, y)); y += l.height
    import textwrap
    sub = "\n".join(textwrap.wrap(sub, 120))
    out = Image.new("RGB", (strip.width, strip.height + 50 + 20 * (sub.count("\n") + 1)), (24, 24, 32))
    out.paste(strip, (0, 0))
    d = ImageDraw.Draw(out)
    try:
        f1 = ImageFont.truetype("DejaVuSans-Bold.ttf", 20); f2 = ImageFont.truetype("DejaVuSans.ttf", 15)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.text((12, strip.height + 8), title, fill=(240, 240, 240), font=f1)
    d.multiline_text((12, strip.height + 38), sub, fill=(190, 190, 200), font=f2, spacing=4)
    out.save(os.path.join(ROOT, "docs", "mockups", name))
    return name

names = [
    sheet("status0_today.png", "0. Today's status line (from the cartridge)",
          "Countdown; each Centurion's name (the one in play inverse), lives (hearts) and shields.",
          [line(LIVE, icons(LIVE))]),
    sheet("status1_one_line.png", "1. One line: a short energy bar after each name",
          "The line stays one row. Each bar is 3 characters: 8 units of normal energy, then up to 4 more from "
          "energy cells, past the tick. Shown: Jake full (8), Ace hurt (3), Max padded (11). Bars in the text's colour: "
          "no sprites left to tint them. The line is full - no spaces left.",
          optA(False)),
    sheet("status2_two_lines.png", "2. Two lines: today's line, and a long bar under each hero",
          "Bars 6 characters long, in each hero's own colour (the second line's interrupt moves three sprites "
          "under them). A tick marks the normal maximum (8); energy cells pad past it, up to 12. "
          "Costs 8 more screen lines at the very bottom.",
          optB(True)),
    sheet("status3_two_lines_blue.png", "3. Two lines, only the hearts red (Josh)",
          "Josh's pick, his colours: the bars and the shields in the text's light blue; the hearts are the only "
          "other colour. Tick at the normal maximum (8); energy cells pad past it, up to 12. "
          "Shown: Jake full (8), Ace hurt (3), Max padded (11).",
          optB(False, False)),
]
print(names)
