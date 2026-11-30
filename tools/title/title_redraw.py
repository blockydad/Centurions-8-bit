"""Native redraw of the title screen (globe version) at 800XL resolution.

Instead of converting a picture, every element is drawn as a *class*
(letter face, 3D side, ray, subtitle, globe...) and each class gets a
deliberately chosen color, per scanline. Output models ANTIC mode 4
character graphics: 160x192 pixels (each pixel 2x as wide as tall),
background + PF0/PF1 everywhere, and each 4-pixel cell picks PF2 or PF3.
Colors may change on every scanline (display list interrupts).

Usage: python3 tools/title/title_redraw.py <font.ttf> <out_preview.png> [reference.png]
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = sys.argv[1]
OUT = sys.argv[2]
REF = sys.argv[3] if len(sys.argv) > 3 else None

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
VP = (W // 2, 290)              # vanishing point = globe center

BG, FACE, SIDE, RAY_R, RAY_B, SUB, SUB_INK, RIM, GLOBE_D, GLOBE_L, FIG, GLINT = range(12)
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
logo = arch_place(text_mask("CENTURIONS", 200, track=6), W / 2,
                  top_mid=18, top_end=34, bot_mid=118, bot_end=196, width=600)

# 3D extrusion: sweep the faces toward the vanishing point
side = np.zeros_like(logo)
ys, xs = np.nonzero(logo)
for t in np.linspace(0.02, 0.16, 14):
    sy = (ys + (VP[1] - ys) * t).astype(int)
    sx = (xs + (VP[0] - xs) * t).astype(int)
    side[sy, sx] = True
side &= ~logo

# Rays: alternating red/blue wedges fanning up from the globe, behind the logo
yy, xx = np.mgrid[0:H, 0:W]
ang = np.degrees(np.arctan2(VP[1] - yy, xx - VP[0]))     # 0 = right, 90 = up
rad = np.hypot((xx - VP[0]) / 1.0, (yy - VP[1]) / 1.0)
rayzone = (ang > 18) & (ang < 162) & (rad < 215) & (rad > 70)
sector = ((ang - 18) / 9.0).astype(int)                   # 16 wedges
cls[rayzone & (sector % 2 == 0)] = RAY_R
cls[rayzone & (sector % 2 == 1)] = RAY_B

cls[side] = SIDE
cls[logo] = FACE

# Subtitle: POWER XTREME, gently arched, yellow with a dark outline
sub = arch_place(text_mask("POWER", 80, track=6), W / 2 - 92,
                 top_mid=170, top_end=182, bot_mid=200, bot_end=212, width=150)
_x = Image.new("L", (W, H), 0)
_d = ImageDraw.Draw(_x)
_xc = W / 2 + 6
_d.line([(_xc - 20, 162), (_xc + 20, 208)], fill=255, width=14)   # big X, drawn as two strokes
_d.line([(_xc + 20, 162), (_xc - 20, 208)], fill=255, width=14)
sub |= np.asarray(_x) > 127
sub |= arch_place(text_mask("TREME", 80, track=6), W / 2 + 102,
                 top_mid=170, top_end=182, bot_mid=200, bot_end=212, width=150)
ink = np.zeros_like(sub)
for dy in range(-2, 3):
    for dx in range(-4, 5):
        ink |= np.roll(np.roll(sub, dy, 0), dx, 1)
cls[ink & ~sub] = SUB_INK
cls[sub] = SUB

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

# ---- reduce to Atari pixels: majority class per 4x2 block ----------------
A = np.zeros((192, 160), np.uint8)
for y in range(192):
    for x in range(160):
        blk = cls[y * SY:(y + 1) * SY, x * SX:(x + 1) * SX].ravel()
        # thin features (outlines, glints) win ties against background
        counts = np.bincount(blk, minlength=12)
        if counts[BG] == len(blk):
            A[y, x] = BG
        else:
            counts[BG] = counts[BG] // 2
            A[y, x] = counts.argmax()

# ---- colors per class (face gradient follows the letter height) ---------
face_top, face_bot = 9, 98          # Atari rows spanned by letter faces
grad = [(255, 236, 80), (255, 196, 40), (250, 140, 24), (240, 84, 20), (214, 40, 24)]


def face_color(y):
    t = np.clip((y - face_top) / (face_bot - face_top), 0, 1) * (len(grad) - 1)
    i = int(t)
    j = min(i + 1, len(grad) - 1)
    f = t - i
    return snap(np.array(grad[i]) * (1 - f) + np.array(grad[j]) * f)


base = {BG: snap((16, 20, 80)), SIDE: snap((110, 14, 40)), RAY_R: snap((150, 30, 60)),
        RAY_B: snap((60, 70, 170)), SUB: snap((255, 236, 70)), SUB_INK: snap((30, 10, 20)),
        RIM: snap((120, 130, 150)), GLOBE_D: snap((30, 90, 200)), GLOBE_L: snap((90, 200, 250)),
        FIG: snap((255, 110, 30)), GLINT: snap((255, 255, 255))}

img = np.zeros((192, 160, 3))
violations = 0
for y in range(192):
    colors = dict(base)
    colors[FACE] = face_color(y)
    row = A[y]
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
            img[y, cx + k] = colors[c]
    if len(used) > 4:
        violations += sum((row == c).sum() for c in used[4:])

print(f"cells/pixels forced to a fallback color: {violations}")
pre = Image.fromarray(img.astype(np.uint8)).resize((640, 384), Image.NEAREST)
if REF:
    ref = Image.open(REF).convert("RGBA")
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
