"""Boss-room mock-ups at the game's real proportions: a 40 x 24 grid of
mode-4 characters (4 x 8 pixels each, 4 colours), the Centurions' real
8 x 20 sprites, the game's real floor / wall / machine characters, the
emulator's palette. The bosses are placeholder figures (size and colour
only - their art is still to be designed)."""
import sys, runpy, io, contextlib
import os; _HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE)
from PIL import Image, ImageDraw, ImageFont
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path(os.path.join(_HERE, "make_assets.py"))
from backgrounds import panels
PAL = open(os.path.join(_HERE, "..", "..", ".toolsrc", "atari800", "act", "Real.act"), "rb").read()
def rgb(c): return tuple(PAL[(c & 0xFE) * 3:(c & 0xFE) * 3 + 3])

GLYPHS, OVL, FRAMES, HC = G["GLYPHS"], G["JAM_OVL"], G["FRAMES"], G["HERO_COLORS"]
SX, SY = 5, 3                         # screen pixel -> image (mode-4 pixel ~1.6:1 wide)
W, H = 160, 192

def bits(g):                          # glyph bytes -> rows of 4 pixel values
    return [[(b >> (6 - 2 * k)) & 3 for k in range(4)] for b in g]

class Screen:
    def __init__(self, rows, regs, bands=None):
        """rows: 24 strings of 40 symbols; regs: default colour registers
        {BAK, PF0, PF1, PF2, PF3}; bands: [(first_row, regs)] changes from a
        row down (the display-list interrupts)."""
        self.rows = rows
        self.regs = regs
        self.bands = bands or []
        self.code = [[0] * 40 for _ in range(24)]
        self.extra = {}                       # code -> glyph bytes (boss art etc.)
        bg_glyphs, bg_code = panels(rows)
        self.bgg = bg_glyphs
        for r in range(24):
            for c in range(40):
                s = rows[r][c]
                if s == ".":
                    self.code[r][c] = bg_code(r, c)
                elif s in "#x":
                    border = r in (0, 23) or c in (0, 39)
                    self.code[r][c] = 20 + (r + c) % 2 if border else 1
                elif s == "=":
                    L = c == 0 or rows[r][c - 1] != "="
                    R = c == 39 or rows[r][c + 1] != "="
                    self.code[r][c] = 24 if L and not R else 25 if R and not L else 2
        self.sprites = []                     # (x, y, frame rows, colours)
        self.p3 = []                          # (x, y, pixel rows, colour): a one-colour player
        self.marks = []

    def glyph(self, code):
        c = code & 0x7F
        if code in self.extra: return self.extra[code]
        if c in self.extra: return self.extra[c]
        if c in self.bgg: return G["char"](self.bgg[c])
        if c in OVL: return OVL[c]
        return GLYPHS.get(c, [0] * 8)

    def regs_at(self, row):
        r = dict(self.regs)
        for first, rg in self.bands:
            if row >= first: r.update(rg)
        return r

    def put(self, r, c, code): self.code[r][c] = code

    def art(self, r0, c0, rows, base, inverse_rows=()):
        """Character art from pixel strings (each 4 * cols wide, 8 * rows tall):
        cut into cells, given codes base, base + 1, ..."""
        n = base
        for cr in range(len(rows) // 8):
            for cc in range(len(rows[0]) // 4):
                g = G["char"]([row[cc * 4:cc * 4 + 4] for row in rows[cr * 8:cr * 8 + 8]])
                if any(g):
                    self.extra[n] = g
                    self.code[r0 + cr][c0 + cc] = n | (0x80 if (cr in inverse_rows) else 0)
                    n += 1
        return n

    def hero(self, x, y, who, frame="idle", mirror=False):
        self.sprites.append((x, y, FRAMES[frame], HC[who], mirror))

    def render(self):
        im = Image.new("RGB", (W * SX, H * SY))
        px = im.load()
        d = ImageDraw.Draw(im)
        for r in range(24):
            rg = self.regs_at(r)
            for c in range(40):
                code = self.code[r][c]
                for y, row in enumerate(bits(self.glyph(code))):
                    for k, v in enumerate(row):
                        col = {0: rg["BAK"], 1: rg["PF0"], 2: rg["PF1"],
                               3: rg["PF3"] if code & 0x80 else rg["PF2"]}[v]
                        x0, y0 = (c * 4 + k) * SX, (r * 8 + y) * SY
                        d.rectangle([x0, y0, x0 + SX - 1, y0 + SY - 1], fill=rgb(col))
        for x, y, fr, cols, mir in self.sprites:
            for ly, row in enumerate(fr):
                row = row[::-1] if mir else row
                for k, ch in enumerate(row):
                    if ch in "ogs":
                        col = cols["ogs".index(ch)]
                        x0, y0 = (x + k) * SX, (y + ly) * SY
                        d.rectangle([x0, y0, x0 + SX - 1, y0 + SY - 1], fill=rgb(col))
        for x, y, rows, col in self.p3:
            for ly, row in enumerate(rows):
                for k, ch in enumerate(row):
                    if ch != ".":
                        x0, y0 = (x + k) * SX, (y + ly) * SY
                        d.rectangle([x0, y0, x0 + SX - 1, y0 + SY - 1], fill=rgb(col))
        return im

STD = {"BAK": 0x00, "PF0": 0x94, "PF1": 0x9A, "PF2": 0x0C, "PF3": 0x1E}
