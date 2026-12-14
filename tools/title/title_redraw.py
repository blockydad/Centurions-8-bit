"""Native redraw of the title screen (globe version) at 800XL resolution.

Instead of converting a picture, every element is drawn as a *class*
(letter face, 3D side, ray, subtitle, globe...) and each class gets a
deliberately chosen color, per scanline. Output models ANTIC mode 4
character graphics: 160x192 pixels (each pixel 2x as wide as tall),
background + PF0/PF1 everywhere, and each 4-pixel cell picks PF2 or PF3.
Colors may change on every scanline (display list interrupts).

Usage: python3 tools/title/title_redraw.py <globe|poster> <font.ttf> <out_preview.png> [reference.png]
  globe : logo + rays + subtitle + glowing figure in a globe (globe art)
  poster: logo + rays + subtitle + Ace / Max / Jake traced from the poster
          art and re-colored with a chosen 3-tone palette per hero
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCENE = sys.argv[1]
FONT = sys.argv[2]
OUT = sys.argv[3]
REF = sys.argv[4] if len(sys.argv) > 4 else None
POSTER = SCENE == "poster"

# ---- NTSC GTIA palette (approximation; real hardware is a little richer) --
pal = []
for h in range(16):
    for l in range(8):
        y = 0.05 + l / 7 * 0.9
        if h == 0:
            r = g = b = y
        else:
            ang = (h - 1) / 15 * 2 * np.pi + np.radians(-58)
            s = 0.40
            i_, q = s * np.cos(ang), s * np.sin(ang)
            r = y + 0.956 * i_ + 0.621 * q
            g = y - 0.272 * i_ - 0.647 * q
            b = y - 1.106 * i_ + 1.703 * q
        pal.append([min(1, max(0, c)) * 255 for c in (r, g, b)])
pal = np.array(pal)


def snap(c):
    return pal[np.argmin(((pal - np.array(c, float)) ** 2).sum(1))]


# ---- geometry: draw at 4x horizontal / 2x vertical per Atari pixel -------
SX, SY = 4, 2                   # display units per Atari pixel (2:1 aspect)
W, H = 160 * SX, 192 * SY       # 640 x 384 working canvas, square units
VP = (W // 2, 250) if POSTER else (W // 2, 290)              # vanishing point = globe center

(BG, FACE, SIDE, RAY_R, RAY_B, SUB, SUB_INK, RIM, GLOBE_D, GLOBE_L, FIG, GLINT,
 H_DARK, H_MID, H_LIGHT, SKIN, HAIRC, WORD) = range(18)
NCLS = 18
# (2026-12-13, Josh: the game is "Centurions: Dominion Descent")
# TITLE_SUB=power: the old "POWER X TREME" subtitle (v9); =dominion (default):
# "DOMINION X DESCENT" - the big X in its yellow, the words between
# fire-engine red and maroon with a thin yellow outline matching the X.
SUBTITLE = os.environ.get("TITLE_SUB", "dominion")
# LOGO_FROM=<preview.png>: take "CENTURIONS" (faces and sides) pixel for
# pixel from an earlier preview sheet - the font v9 was drawn with is no
# longer on this machine, and the logo is locked.
LOGO_FROM = os.environ.get("LOGO_FROM")
cls = np.zeros((H, W), np.uint8)


def text_mask(txt, size, track=0):
    f = ImageFont.truetype(FONT, size)
    widths = [f.getbbox(c)[2] - f.getbbox(c)[0] for c in txt]
    tw = sum(widths) + track * (len(txt) - 1)
    asc = f.getbbox("CENTURIONS")
    th = asc[3] - asc[1]
    im = Image.new("L", (tw + 4, th + 4), 0)
    d = ImageDraw.Draw(im)
    x = 2
    for c, w in zip(txt, widths):
        d.text((x - f.getbbox(c)[0], 2 - asc[1]), c, font=f, fill=255)
        x += w + track
    return np.asarray(im) > 127


def arch_place(mask, cx, top_mid, top_end, bot_mid, bot_end, width):
    """Warp a flat text mask onto an arch: each column is stretched between
    an arched top and a (more strongly) arched bottom, like the logo."""
    h, w = mask.shape
    out = np.zeros((H, W), bool)
    for X in range(int(cx - width / 2), int(cx + width / 2)):
        u = (X - cx) / (width / 2)
        sx = int((u + 1) / 2 * (w - 1))
        if not (0 <= sx < w) or not (0 <= X < W):
            continue
        t = top_mid + (top_end - top_mid) * u * u
        b = bot_mid + (bot_end - bot_mid) * u * u
        ys = np.arange(int(t), int(b))
        src = ((ys - t) / (b - t) * (h - 1)).astype(int)
        ok = (ys >= 0) & (ys < H)
        out[ys[ok], X] = mask[src[ok], sx]
    return out


# Main logo
if POSTER:   # flatter arch, as in the poster
    logo = arch_place(text_mask("CENTURIONS", 200, track=6), W / 2,
                      top_mid=8, top_end=22, bot_mid=86, bot_end=128, width=600)   # compact: room for the heroes
else:
    logo = arch_place(text_mask("CENTURIONS", 200, track=6), W / 2,
                      top_mid=18, top_end=34, bot_mid=118, bot_end=196, width=600)

# 3D extrusion: sweep the faces toward the vanishing point
side = np.zeros_like(logo)
ys, xs = np.nonzero(logo)
for t in np.linspace(0.02, 0.16, 14):
    sy = (ys + (VP[1] - ys) * t).astype(int)
    sx = (xs + (VP[0] - xs) * t).astype(int)
    side[sy, sx] = True
if POSTER:
    # Simple 3D (Josh): no zoom toward a vanishing point; a short, straight
    # block extrusion down and to the right.
    side = np.zeros_like(logo)
    for k in range(1, 9):
        side |= np.roll(np.roll(logo, k, 0), k, 1)
side &= ~logo

# Rays: alternating red/blue wedges fanning up from the globe, behind the logo
yy, xx = np.mgrid[0:H, 0:W]
ang = np.degrees(np.arctan2(VP[1] - yy, xx - VP[0]))     # 0 = right, 90 = up
rad = np.hypot((xx - VP[0]) / 1.0, (yy - VP[1]) / 1.0)
rayzone = (ang > 18) & (ang < 162) & (rad < 215) & (rad > 70)
if POSTER:
    rayzone = (ang > 14) & (ang < 166) & (rad < 196) & (rad > 40) & (yy < 204)
sector = ((ang - 18) / 9.0).astype(int)                   # 16 wedges
if POSTER:
    rayzone[:] = False          # no rays: subtitle sits in plain blue space
cls[rayzone & (sector % 2 == 0)] = RAY_R
cls[rayzone & (sector % 2 == 1)] = RAY_B

cls[side] = SIDE
cls[logo] = FACE

SUB_DY = -36 if POSTER else 0     # poster: compact banner, subtitle higher
# Subtitle: POWER XTREME, gently arched, yellow with a dark outline
if SUBTITLE == "dominion":
    # DOMINION X DESCENT (Josh, 2026-12-13): the words in a blocky pixel font
    # drawn straight at Atari resolution (5 px x 7 rows, each row doubled -
    # at this size a squeezed outline font loses strokes and counters),
    # fire-engine-red-to-maroon with a thin yellow outline (1 px at the
    # sides, 2 rows above and below - it looks even at the 2:1 pixel);
    # letter counters stay background. The big X as before, yellow.
    # bold block letters, 12 rows tall (v11, Josh: smaller): verticals 2 px,
    # horizontals 2 rows; each letter a list of rectangles (x0, x1, y0, y1),
    # inclusive. D and O 7 px wide: a 3 px counter, lined in yellow inside.
    LH = 12
    GLYPH = {
        "D": (7, [(0, 1, 0, 11), (0, 4, 0, 1), (0, 4, 10, 11), (5, 6, 2, 9), (4, 5, 1, 10)]),
        "O": (7, [(1, 5, 0, 1), (1, 5, 10, 11), (0, 1, 1, 10), (5, 6, 1, 10)]),
        "M": (7, [(0, 1, 0, 11), (5, 6, 0, 11), (2, 2, 1, 4), (3, 3, 3, 6), (4, 4, 1, 4)]),
        "I": (4, [(0, 3, 0, 1), (0, 3, 10, 11), (1, 2, 0, 11)]),
        "N": (6, [(0, 1, 0, 11), (4, 5, 0, 11), (2, 2, 1, 6), (3, 3, 5, 10)]),
        "E": (5, [(0, 1, 0, 11), (0, 4, 0, 1), (0, 3, 5, 6), (0, 4, 10, 11)]),
        "S": (5, [(1, 4, 0, 1), (0, 1, 1, 6), (1, 3, 5, 6), (3, 4, 5, 10), (0, 3, 10, 11)]),
        "C": (5, [(1, 4, 0, 1), (0, 1, 1, 10), (1, 4, 10, 11)]),
        "T": (6, [(0, 5, 0, 1), (2, 3, 0, 11)]),
    }
    def _pix(word):
        width = sum(GLYPH[c][0] for c in word) + len(word) - 1
        out = np.zeros((LH, width), bool)
        x = 0
        for ch in word:
            w, rects = GLYPH[ch]
            for (a, b, c, d) in rects:
                out[c:d + 1, x + a:x + b + 1] = True
            x += w + 1                                    # 1 px between letters
        return out
    # (v12, Josh: the words stacked, the X between them, all centred - the
    # two words' different lengths unbalanced the line):
    #     DOMINION
    #        X
    #     DESCENT
    # Rows: the logo's lowest row over the middle is 50; 4 rows of space;
    # DOMINION's outline from row 55 (letters 57-68), the X rows 71-86
    # (taller than the letters, upright), DESCENT's letters 89-100 (outline
    # to 102); 4 rows of space; the heroes from row 107 (moved down
    # HERO_SHIFT rows, their feet cut by as much).
    # Painted into the Atari picture after the heroes (SUBPAINT).
    WROWS = (57, 89)
    XROWS = (71, 87)                                      # the X: rows 71-86
    wd, wc = _pix("DOMINION"), _pix("DESCENT")
    at = np.zeros((192, 160), bool)
    for wm, wr in ((wd, WROWS[0]), (wc, WROWS[1])):
        x0 = 80 - wm.shape[1] // 2
        at[wr:wr + LH, x0:x0 + wm.shape[1]] = wm
    # outline: on the outside of the letters, and (v11) lining the counters
    from scipy import ndimage as _nd
    near = np.zeros_like(at)
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(at, dy, 0), dx, 1)
    inner = np.zeros_like(at)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
        inner |= np.roll(np.roll(at, dy, 0), dx, 1)
    lab, _n = _nd.label(~at)
    outside = lab == lab[0, 0]
    edge = (near & ~at & outside) | (inner & ~at & ~outside)
    _x = Image.new("L", (W, H), 0)
    _d = ImageDraw.Draw(_x)
    _xc = W / 2
    _yt, _yb = XROWS[0] * SY, XROWS[1] * SY - 1
    _d.line([(_xc - 15, _yt), (_xc + 15, _yb)], fill=255, width=12)   # the X, two strokes
    _d.line([(_xc + 15, _yt), (_xc - 15, _yb)], fill=255, width=12)
    _xa = (np.asarray(_x) > 127).reshape(192, SY, 160, SX).mean((1, 3)) >= 0.5
    SUBPAINT = [(edge, SUB), (at, WORD), (_xa, SUB)]
    sub = None
else:
  sub = arch_place(text_mask("POWER", 80, track=8), W / 2 - 100,
                   top_mid=148 + SUB_DY, top_end=150 + SUB_DY, bot_mid=180 + SUB_DY, bot_end=182 + SUB_DY, width=168)
  _x = Image.new("L", (W, H), 0)
  _d = ImageDraw.Draw(_x)
  _xc = W / 2 + 6
  _d.line([(_xc - 20, 140 + SUB_DY), (_xc + 20, 188 + SUB_DY)], fill=255, width=14)   # big X, drawn as two strokes
  _d.line([(_xc + 20, 140 + SUB_DY), (_xc - 20, 188 + SUB_DY)], fill=255, width=14)
  sub |= np.asarray(_x) > 127
  sub |= arch_place(text_mask("TREME", 80, track=8), W / 2 + 112,
                   top_mid=148 + SUB_DY, top_end=150 + SUB_DY, bot_mid=180 + SUB_DY, bot_end=182 + SUB_DY, width=168)
  ink = np.zeros_like(sub)
  for dy in range(-2, 3):
      for dx in range(-4, 5):
          ink |= np.roll(np.roll(sub, dy, 0), dx, 1)
  cls[ink & ~sub] = SUB_INK
  cls[sub] = SUB

if not POSTER:
    # Globe with rim, two-tone shading, and the glowing X-pose figure
    gr = 84
    dg = np.hypot((xx - VP[0]), (yy - VP[1]))
    cls[dg < gr + 6] = RIM
    cls[dg < gr] = GLOBE_D
    cls[np.hypot(xx - VP[0], (yy - VP[1] + 10) * 1.1) < gr * 0.72] = GLOBE_L
    fig = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(fig)
    cx, cy = VP
    d.ellipse([cx - 13, cy - 72, cx + 13, cy - 44], fill=255)                 # head
    d.polygon([(cx - 15, cy - 44), (cx + 15, cy - 44), (cx + 11, cy + 8), (cx - 11, cy + 8)], fill=255)
    d.line([(cx - 12, cy - 38), (cx - 78, cy - 64)], fill=255, width=17)    # arms up
    d.line([(cx + 12, cy - 38), (cx + 78, cy - 64)], fill=255, width=17)
    d.line([(cx - 7, cy + 4), (cx - 48, cy + 74)], fill=255, width=19)      # legs
    d.line([(cx + 7, cy + 4), (cx + 48, cy + 74)], fill=255, width=19)
    fm = np.asarray(fig) > 127
    cls[fm & (dg < gr + 6)] = FIG
    for gx, gy in [(-6, -26), (6, -26), (0, -12)]:
        cls[cy + gy - 2:cy + gy + 2, cx + gx - 4:cx + gx + 4] = GLINT


# ---- heroes (poster scene): traced from the hero cel art -----------------
# docs/reference/heroes_reference.png (clean outlines, flat colors). The
# heroes are cut out from the brown background, shrunk to Atari pixels, and
# each re-colored with his own palette: dark (outlines, holes, dark hair),
# main suit color, second suit color, and skin. Order as in the art:
# Jake (left), Max (center), Ace (right). Color registers are reloaded as
# the beam crosses each hero's column.
HEROES = [((0, 58), [(8, 8, 8), (240, 128, 5), (5, 60, 70)]),       # Jake: black / orange / teal
          ((58, 102), [(8, 8, 8), (90, 160, 5), (60, 80, 95)]),     # Max: black / green / slate
          ((102, 160), [(8, 8, 8), (30, 80, 190), (190, 185, 215)])]  # Ace: black / blue / lavender
HERO_TOP = 80
HERO_SHIFT = 27 if (POSTER and SUBTITLE == "dominion") else 0   # (v12: room for the stacked subtitle)
HAIRCOL = [(80, 50, 25), (14, 10, 10), (235, 200, 90)]   # Jake brown, Max black, Ace blond
HEROREF = sys.argv[5] if len(sys.argv) > 5 else "docs/reference/heroes_reference.png"

# ---- reduce to Atari pixels: majority class per 4x2 block ----------------
A = np.zeros((192, 160), np.uint8)
for y in range(192):
    for x in range(160):
        blk = cls[y * SY:(y + 1) * SY, x * SX:(x + 1) * SX].ravel()
        # thin features (outlines, glints) win ties against background
        counts = np.bincount(blk, minlength=NCLS)
        if counts[BG] == len(blk):
            A[y, x] = BG
        else:
            counts[BG] = counts[BG] // 2
            if POSTER and y >= HERO_TOP:
                counts[BG] = 0          # crisp figure edges
            A[y, x] = counts.argmax()

if POSTER:
    from scipy import ndimage as nd
    src = np.asarray(Image.open(HEROREF).convert('RGB')).astype(int)[:742, 14:1065]
    r_, g_, b_ = src[..., 0], src[..., 1], src[..., 2]
    mx = src.max(2)
    # background: dull olive/brown, never bright, never blue- or green-dominant
    bgl = (b_ < 0.5 * np.maximum(r_, g_)) & (g_ < 1.25 * r_) & (mx > 28) & (mx < 115)
    # seal small gaps in the black outlines so the background can't leak
    # into dark-brown hair (Jake's hair is nearly the background's brown)
    bgl &= ~nd.binary_dilation(mx < 22, iterations=2)
    lab, n = nd.label(bgl)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    sizes = nd.sum(np.ones_like(lab), lab, range(1, n + 1))
    meanmx = nd.mean(mx, lab, range(1, n + 1))
    keep = np.zeros(n + 1, bool)
    for i in range(1, n + 1):
        # enclosed pockets count as background only if olive-bright (not hair)
        keep[i] = (i in border) or (sizes[i - 1] > 400 and meanmx[i - 1] > 55)
    hero = nd.binary_opening(~keep[lab], iterations=2)
    lab2, n2 = nd.label(hero)
    s2 = nd.sum(hero, lab2, range(1, n2 + 1))
    hero = nd.binary_fill_holes(np.isin(lab2, np.nonzero(s2 > 1500)[0] + 1))
    # per-pixel class at full resolution
    skin = (r_ > 170) & (g_ > 110) & (g_ < 210) & (b_ > 70) & (b_ < 190) & (r_ - b_ > 45)
    blond = (r_ > 150) & (g_ > 95) & (b_ < 70) & (r_ - g_ < 80) & (np.arange(src.shape[0])[:, None] < 150)
    dark = mx < 48
    refcols = {0: [(240, 128, 5), (5, 55, 64)], 1: [(90, 158, 5), (55, 76, 90)], 2: [(20, 70, 160), (180, 175, 200)]}
    CUTS = [(0, 324), (324, 666), (666, src.shape[1])]       # source columns per hero
    ys, xs = np.nonzero(hero)
    top, bot = ys.min(), ys.max()
    rows = 192 - HERO_TOP
    sc = rows / (bot - top + 1)                               # Atari rows per source pixel
    CENTERS = (30, 80, 130)
    for hi, ((c0, c1), cxa) in enumerate(zip(CUTS, CENTERS)):
        m = hero.copy(); m[:, :c0] = False; m[:, c1:] = False
        hx = np.nonzero(m.any(0))[0]
        main_c, sec_c = (np.array(v) for v in refcols[hi])
        dm = ((src - main_c) ** 2).sum(2); ds = ((src - sec_c) ** 2).sum(2)
        k = np.where(dark, H_DARK, np.where(skin, SKIN, np.where(dm <= ds, H_MID, H_LIGHT)))
        # hair: the head's top, not skin; brown (Jake), black (Max), blond (Ace)
        hy = np.nonzero(m.any(1))[0]
        headzone = np.zeros_like(m); headzone[hy.min():hy.min() + int(0.075 * (hy.max() - hy.min())), :] = True
        hairpix = m & headzone & ~skin & (((r_ > g_) & (g_ >= b_) & (mx < 140)) | blond | dark)
        k[hairpix] = HAIRC
        k[~m] = BG
        wpx = int(round((hx.max() - hx.min() + 1) * sc / 2))   # mode-4 pixels are 2x wide
        x0 = cxa - wpx // 2
        for ay in range(rows):
            sy0 = int(top + ay / sc); sy1 = max(sy0 + 1, int(top + (ay + 1) / sc))
            for ax in range(wpx):
                sx0 = int(hx.min() + ax * 2 / sc); sx1 = max(sx0 + 1, int(hx.min() + (ax + 1) * 2 / sc))
                blk = k[sy0:sy1, sx0:sx1].ravel()
                cnt = np.bincount(blk, minlength=NCLS).astype(float)
                if cnt[BG] > 0.5 * len(blk):
                    continue
                cnt[BG] = 0
                cnt[H_DARK] *= 1.4                             # keep holes and seams visible
                cnt[SKIN] *= 1.25                              # small faces and fists survive
                A[HERO_TOP + ay, x0 + ax] = cnt.argmax()
    # Max: remove the thin green strip dangling below his right elbow
    # (screen left); the outline pass below re-closes the elbow's edge.
    A[118:125, 65:68] = BG
    # Thin outline (Josh v6 feedback): exactly one dark pixel at every edge.
    isH = np.isin(A, (H_DARK, H_MID, H_LIGHT, SKIN, HAIRC)); isH[:HERO_TOP] = False
    # 1-pixel outline everywhere, but only where the figure's edge pixel isn't
    # already dark: the edge is never more than one dark pixel thick.
    lit = isH & (A != H_DARK)
    ring = np.zeros_like(isH)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        ring |= np.roll(np.roll(lit, dy, 0), dx, 1)
    A[ring & ~isH & (np.arange(192)[:, None] >= HERO_TOP)] = H_DARK
    # Hand-placed face marks (Josh v6 feedback): black slits on the traced faces.
    # Jake's right eye is already in the trace (row 100, col 29, touching
    # the screen-left edge of his face); his left eye mirrors it.
    FACE_MARKS = [(100, 32),                           # Jake: his left eye, level with his right
                  (104, 30),                           # Jake: mouth (1 px, low, toward his right)
                  (98, 133)]                           # Ace: mouth (1 px, low)
    for (fy, fx) in FACE_MARKS:
        A[fy, fx] = H_DARK
    # Ace's trunk (Josh, 2026-12-13: the light pixels there read as "IF"):
    # blue briefs with one light V down the middle, as in the cel art.
    tr = A[124:133, 126:136]
    tr[tr == H_LIGHT] = H_MID
    for vy, (va, vb) in zip(range(124, 136), [(128, 134)] * 2 + [(129, 133)] * 3 + [(130, 132)] * 7):
        for vx in range(va, vb):
            if A[vy, vx] == H_MID:
                A[vy, vx] = H_LIGHT


# ---- colors per class (face gradient follows the letter height) ---------
face_top, face_bot = (4, 64) if POSTER else (9, 98)          # Atari rows spanned by letter faces
grad = [(255, 236, 80), (255, 196, 40), (250, 140, 24), (240, 84, 20), (214, 40, 24)]


def face_color(y):
    t = np.clip((y - face_top) / (face_bot - face_top), 0, 1) * (len(grad) - 1)
    i = int(t)
    j = min(i + 1, len(grad) - 1)
    f = t - i
    return snap(np.array(grad[i]) * (1 - f) + np.array(grad[j]) * f)


base = {BG: snap((16, 20, 80)), SIDE: snap((110, 14, 40)), RAY_R: snap((150, 30, 60)),
        RAY_B: snap((60, 70, 170)), SUB: snap((255, 236, 70)), SUB_INK: snap((30, 10, 20)),
        WORD: snap((155, 2, 0)),        # (GTIA $42: fire-engine red to maroon)
        RIM: snap((120, 130, 150)), GLOBE_D: snap((30, 90, 200)), GLOBE_L: snap((90, 200, 250)),
        FIG: snap((255, 110, 30)), GLINT: snap((255, 255, 255)), SKIN: snap((235, 170, 130))}
if POSTER:
    base[BG] = snap((36, 36, 128))


if HERO_SHIFT:
    # the heroes HERO_SHIFT rows lower (drawn as before; their feet run off
    # the bottom of the screen by as much)
    A[HERO_TOP + HERO_SHIFT:] = A[HERO_TOP:192 - HERO_SHIFT].copy()
    A[HERO_TOP:HERO_TOP + HERO_SHIFT] = BG

if LOGO_FROM:
    # the locked logo, pixel for pixel, from the earlier preview (its lower
    # 384 rows hold the 640 x 384 preview)
    _old = np.asarray(Image.open(LOGO_FROM).convert("RGB")).astype(int)
    _old = _old[-384:, :][::2, 1::4]
    _side = snap((110, 14, 40))
    A[:HERO_TOP][np.isin(A[:HERO_TOP], (FACE, SIDE))] = BG
    for y in range(HERO_TOP):
        for x in range(160):
            if A[y, x] != BG:
                continue
            if (np.abs(_old[y, x] - face_color(y)) < 1).all():
                A[y, x] = FACE
            elif (np.abs(_old[y, x] - _side) < 1).all():
                A[y, x] = SIDE

if SUBTITLE == "dominion":
    for _m, _c in SUBPAINT:
        A[_m] = _c

img = np.zeros((192, 160, 3))
violations = 0
for y in range(192):
    colors = dict(base)
    colors[FACE] = face_color(y)
    row = A[y]
    if POSTER and y >= HERO_TOP:
        for cx in range(0, 160, 4):
            cell = row[cx:cx + 4].copy()
            cell[cell == HAIRC] = HAIRC
            lightlike = (cell == H_LIGHT) | (cell == HAIRC)
            if lightlike.any() and (cell == SKIN).any() and False:
                pass
            if (cell == H_LIGHT).any() and (cell == SKIN).any():
                keep = H_LIGHT if (cell == H_LIGHT).sum() > (cell == SKIN).sum() else SKIN
                drop = SKIN if keep == H_LIGHT else H_LIGHT
                violations += int((cell == drop).sum())
                cell[cell == drop] = H_MID
            for k in range(4):
                x, c = cx + k, cell[k]
                col = colors.get(c, colors[BG])
                if c in (H_DARK, H_MID, H_LIGHT, HAIRC):
                    for zi, ((x0, x1), p3) in enumerate(HEROES):
                        if x0 <= x < x1:
                            col = snap(HAIRCOL[zi]) if c == HAIRC else snap(p3[c - H_DARK])
                img[y, x] = col
        continue
    used = [c for c in np.unique(row) if c != BG]
    # most frequent classes get PF0/PF1 (usable in every cell); the rest
    # share PF2/PF3, chosen per 4-pixel cell. Extra classes fall back.
    used.sort(key=lambda c: -(row == c).sum())
    regs = used[:4]
    for cx in range(0, 160, 4):
        cell = row[cx:cx + 4]
        need = [c for c in np.unique(cell) if c != BG and c in regs[2:]]
        allowed = set(regs[:2]) | set(need[:1])
        for k in range(4):
            c = cell[k]
            if c != BG and c not in allowed:
                violations += 1
                # nearest allowed color
                opts = [BG] + list(allowed)
                c = min(opts, key=lambda o: ((colors[o] - colors[c]) ** 2).sum())
            col = colors.get(c)
            if c in (H_DARK, H_MID, H_LIGHT):
                for (x0, x1), p3 in HEROES:
                    if x0 <= cx + k < x1:
                        col = snap(p3[c - H_DARK])
            img[y, cx + k] = col
    if len(used) > 4:
        violations += sum((row == c).sum() for c in used[4:])

print(f"cells/pixels forced to a fallback color: {violations}")
pre = Image.fromarray(img.astype(np.uint8)).resize((640, 384), Image.NEAREST)
if REF:
    ref = Image.open(HEROREF if POSTER else REF).convert("RGBA")
    bgc = tuple(int(v) for v in base[BG]) + (255,)
    o = Image.new("RGBA", ref.size, bgc)
    o.alpha_composite(ref)
    o = o.convert("RGB").resize((int(ref.width * 384 / ref.height), 384), Image.LANCZOS)
    sheet = Image.new("RGB", (640, 800), (30, 30, 30))
    sheet.paste(o, ((640 - o.width) // 2, 0))
    sheet.paste(pre, (0, 416))
    sheet.save(OUT)
else:
    pre.save(OUT)
