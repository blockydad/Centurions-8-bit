"""Boss-room mock-ups (Josh, 2026-12-12): python3 tools/citadel/boss_mockups.py
writes docs/mockups/mock*.png. Placeholder boss figures (size and colour only)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_mockups_render import Screen, STD, rgb, SX, SY, W, H
from PIL import Image, ImageDraw, ImageFont

def dbl(rows):                         # each art row = 2 screen lines
    out = []
    for r in rows: out += [r, r]
    return out

# placeholders: size and colours only (the art is still to be designed)
TERROR = dbl([
    "000000000222222000000000",
    "000000002111111200000000",
    "000000021111111120000000",
    "000000021333333120000000",   # visor (row 3: inverse cells -> glowing)
    "000000021111111120000000",
    "000000002111111200000000",
    "000022222211112222220000",
    "000211111112211111112000",
    "002111111122221111111200",
    "021111131112211131111120",
    "021112131111111131211120",
    "021112111133331111211120",
    "021112111131131111211120",
    "021112111133331111211120",
    "021112111111111111211120",
    "021112211111111112211120",
    "002222021111111120222200",
    "000333002111111200333000",
    "000333002111111200333000",
    "000000002111111200000000",
    "000000002110011200000000",
    "000000002110011200000000",
    "000000002110011200000000",
    "000000002110011200000000",
    "000000002110011200000000",
    "000000022110011220000000",
    "000000222210012222000000",
    "000002222200002222200000",
])
HACKER = dbl([
    "0000022222200000",
    "0000211111120000",
    "0002133113312000",
    "0002111111112000",
    "0000211331120000",
    "0002221111222000",
    "0021111221111200",
    "0211211111121120",
    "2112111111112112",
    "3302111331112033",
    "3302111111112033",
    "0002111111112000",
    "0000211111120000",
    "0000211001120000",
    "0000211001120000",
    "0000211001120000",
    "0002211001122000",
    "0022210001222200",
    "0222200000222220",
    "0000000000000000",
])

def base_rows(header=0):
    """Three levels, side walls; header: rows given to a banner at the top."""
    rows = ["#" * 40]
    for _ in range(header): rows.append("#" * 40)
    sizes = {0: (7, 7, 6), 2: (6, 6, 6)}[header]
    for k, n in enumerate(sizes):
        rows += ["#" + "." * 38 + "#"] * n
        rows.append("#" + "=" * 38 + "#" if k < 2 else "#" * 40)
    assert len(rows) == 24, len(rows)
    return rows, sizes

def machine(s, r_bottom, c):            # the paralysis machine (the jammer's)
    for k, codes in enumerate([(112, 112, 112), (110 | 0x80, 111, 110 | 0x80), (112, 112, 112)]):
        for j, code in enumerate(codes):
            s.put(r_bottom - 2 + k, c + j, code)

def floors(sizes, header=0):
    """Top line of each level's floor."""
    out, r = [], 1 + header
    for n in sizes:
        r += n
        out.append(r * 8)
        r += 1
    return out

def label(im, text, sub):
    import textwrap
    sub = "\n".join(textwrap.wrap(sub, 92))
    pad = 44 + 20 * (sub.count("\n") + 1)
    out = Image.new("RGB", (im.width, im.height + pad), (24, 24, 32))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    try:
        f1 = ImageFont.truetype("DejaVuSans-Bold.ttf", 20); f2 = ImageFont.truetype("DejaVuSans.ttf", 15)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.text((12, im.height + 8), text, fill=(240, 240, 240), font=f1)
    d.multiline_text((12, im.height + 38), sub, fill=(190, 190, 200), font=f2, spacing=4)
    return out

def status(im, bar_name, frac, col):
    """The status line (approximate font): the clock, then the boss's meter."""
    h = 8 * SY + 8
    out = Image.new("RGB", (im.width, im.height + h), (0, 0, 0))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.rectangle([0, im.height, im.width, im.height + h], fill=rgb(0x90))
    try: f = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 18)
    except Exception: f = ImageFont.load_default()
    d.text((10, im.height + 4), f"11:42   {bar_name}", fill=rgb(0x9C), font=f)
    x0, x1 = 330, im.width - 20
    d.rectangle([x0, im.height + 8, x1, im.height + h - 8], outline=rgb(0x9C))
    d.rectangle([x0 + 3, im.height + 11, x0 + 3 + int((x1 - x0 - 6) * frac), im.height + h - 11], fill=rgb(col))
    return out

def room(header=0, boss="terror", boss_level=1, own=False):
    rows, sizes = base_rows(header)
    bands = []
    fl = floors(sizes, header)
    lvl_first = [1 + header, 1 + header + sizes[0] + 1, 1 + header + sizes[0] + sizes[1] + 2]
    if own:                                    # the boss's level in his own colours
        pal = {"terror": {"PF0": 0x54, "PF1": 0x5A, "PF2": 0x44},
               "hacker": {"PF0": 0xB4, "PF1": 0xBA, "PF2": 0x26}}[boss]
        bands = [(lvl_first[boss_level], pal), (lvl_first[boss_level] + sizes[boss_level] + 1, dict(STD))]
    s = Screen(rows, dict(STD), bands)
    for k in range(3):                         # a machine on each level
        machine(s, fl[k] // 8 - 1, 33)
    who = ["Jake", "Ace", "Max"]
    for k in range(3):                         # a Centurion on each level
        s.hero(28 + 6 * k, fl[k] - 20, who[k], "idle" if k != boss_level else "aim")
    art, cols = (TERROR, 6) if boss == "terror" else (HACKER, 4)
    tall = len(art) // 8
    top = fl[boss_level] // 8 - tall
    first = lvl_first[boss_level]
    cut = max(0, first - top)                  # (taller than the level: cut off)
    art2 = art[cut * 8:]
    s.art(top + cut, 18, art2, 64, inverse_rows=(0,) if boss == "terror" and cut == 0 else ())
    return s, sizes, cut

shots = []
s, sizes, cut = room()
im = status(s.render(), "TERROR", 0.62, 0x44)
shots.append(("mock1_three_levels.png", label(im, "1. Three levels, Doc Terror on the middle one (placeholder figure)",
              f"Open rows per level {sizes}; 1 ceiling + 3 floors = 24 rows - the whole screen. Health meter in the status line.")))
s, sizes, cut = room(own=True)
im = status(s.render(), "TERROR", 0.62, 0x44)
shots.append(("mock2_his_own_colours.png", label(im, "2. Doc Terror in his own colours (purple / red)",
              "The colours change for his level's screen lines - so its walls, floor and machine change with him.")))
s, sizes, cut = room(boss="hacker", boss_level=0, own=True)
im = status(s.render(), "HACKER", 0.80, 0xB6)
shots.append(("mock3_hacker.png", label(im, "3. Hacker on the top level, in his own colours (placeholder figure)",
              "4 x 5 characters (16 px wide, 40 lines): smaller than Doc Terror, twice a Centurion's height.")))
s, sizes, cut = room(header=2)
im = status(s.render(), "TERROR", 0.62, 0x44)
shots.append(("mock4_with_a_banner.png", label(im, "4. What a 2-row banner at the top would cost",
              f"Levels drop to {sizes} open rows: jumps bump the ceilings; Doc Terror no longer fits on his level ({cut} row cut).")))
# (Josh, after the first four: marginally taller than a Centurion, twice
# as wide - 4 x 3 characters, 16 px x 24 lines; Hacker the same size)
TERROR_S = [
    "0000022222200000", "0000211111120000", "0000213333120000", "0000211111120000",
    "0000021111200000", "0222222112222220", "2111111221111112", "2112111111112112",
    "2112113333112112", "2112111331112112", "2112111111112112", "2112211111122112",
    "3302211111122033", "3300211111120033", "0000211111120000", "0000211001120000",
    "0000211001120000", "0000211001120000", "0000211001120000", "0000211001120000",
    "0000211001120000", "0002211001122000", "0022221001222200", "0222220000222220"]
HACKER_S = [
    "0000002222000000", "0000021111200000", "0000213113120000", "0000211111120000",
    "0000213333120000", "0000021111200000", "0002221111222000", "0021111111111200",
    "0211211111121120", "2112111111112112", "3302111331112033", "3302111111112033",
    "0000211111120000", "0000211111120000", "0000021111200000", "0000021001200000",
    "0000211001120000", "0000211001120000", "0000211001120000", "0002110000112000",
    "0002110000112000", "0021100000011200", "0221100000011220", "2222000000002222"]

def room_small(boss, level, accent):
    """The boss at 4 x 3 characters; his own accent colour (PF2 only) for
    his level's lines - walls stay steel and ice, the machine and the
    floor's end lights there take his accent."""
    rows, sizes = base_rows(0)
    fl = floors(sizes, 0)
    first = [1, 1 + sizes[0] + 1, 1 + sizes[0] + sizes[1] + 2][level]
    s = Screen(rows, dict(STD), [(first, {"PF2": accent}), (first + sizes[level] + 1, {"PF2": STD["PF2"]})])
    for k in range(3):
        machine(s, fl[k] // 8 - 1, 33)
    who = ["Jake", "Ace", "Max"]
    for k in range(3):
        s.hero(28 + 6 * k, fl[k] - 20, who[k], "idle" if k != level else "aim")
    art = TERROR_S if boss == "terror" else HACKER_S
    s.art(fl[level] // 8 - 3, 18, art, 64)
    return s

s = room_small("terror", 1, 0x34)
shots.append(("mock5_terror_smaller.png", label(status(s.render(), "TERROR", 0.62, 0x34),
              "5. Doc Terror at 4 x 3 characters (placeholder figure)",
              "16 px wide, 24 lines: twice a Centurion's width, a little taller. His own colour is the accent only (red): "
              "the walls keep the room's colours; on his level the machine and the floor's end lights take it.")))
s = room_small("hacker", 0, 0xC8)
shots.append(("mock6_hacker_smaller.png", label(status(s.render(), "HACKER", 0.80, 0xC8),
              "6. Hacker the same size, his accent green (placeholder figure)",
              "Same principle, another colour. Both share the room's steel and ice for their bodies; "
              "the accent tells them apart.")))
# (Josh, 2026-12-12, with reference art: Doc Terror crimson armour, dark
# grey undersuit, half his face machine and half human; Hacker turquoise
# with a navy secondary, bald head, bare chest and arm. The machines hang
# from each level's ceiling and keep their own colours.)
# Letters: . black (BAK)   g / n  secondary (PF1 on his rows only)
#          r / t  primary (PF2 on his rows only)   s  skin (player 3)
TERROR_C = [
    "......rrgg......", ".....rrgggg.....", ".....grgs.s.....", ".....gggsss.gg..",
    "......ggsss.gg..", ".......gss.rrrr.", ".rrrrrrgggrrrrr.", "rrr.rrgggrrr.rrr",
    "rgr.rggggrrr.rrr", "rgr.rggggrrr.rrr", "rrr.rrrrrrrr.rrr", "rrr.rrrrrrrggggr",
    "rrr.rrrrrrg...g.", ".gg.rrrrrg..g...", ".gg..rrrr.gg....", ".....rrrrrr.....",
    "....rrr..rrrr...", "....rgg..rrrr...", "....ggg..rrrr...", "....rrr..rgrr...",
    "....grg..rrrr...", "....rrr..rrrr...", "...rrrr..rrrrr..", "..rrrrr.rrrrrr.."]
HACKER_C = [
    "n.......sss.....", ".n.....sssss....", "..t....s.s.s....", "..tt...sssss....",
    "..tt....sss.....", "..tt.ttt.s.ttt..", ".tttttttsssttt..", ".tt..tttsss.ss..",
    "nnnn.tttsss.ss..", "tttt.tttsss.ss..", "tttt.tttttt.ss..", "tttt.tnnnnt.ttt.",
    "tttt.tttttt.tttt", ".tt..tt..nn.tttt", ".....tt..nn..tt.", ".....tt..nn.....",
    "....ttt..ntt....", "....ttt..ttt....", "....t.t..ttt....", "....ttt..ttt....",
    "....ttt..ttt....", "....ttt..ttt....", "...tttt..tttt...", "..ttttt..ttttt.."]
for a_ in (TERROR_C, HACKER_C):
    assert len(a_) == 24 and all(len(r) == 16 for r in a_)

# (Josh, 2026-12-12: show how each ceiling machine is fixed up there.)
# 12 px x 5 lines: the 2 empty lines under the walkway above + the top 3
# lines of the machine's top row (its body squeezed into the 5 below).
# 1 steel, 2 ice, 3 the machine's grey.
MOUNTS = {
    "hangers": ["." + "2" * 10 + ".", "..33....33..",
                "..33....33..", "..33....33..", ".3333333333."],
    "pylon":   ["...222222...", ".....33.....",
                ".....33.....", "....3333....", "..33333333.."],
}
BODY_TOP = ["3333", "3..3", "3333", "3333", "...."]    # its lines 3-7

def mount(s, ceil_row, c0, style, free):
    """Redraw the 3 walkway cells over the machine and the machine's top
    3 cells with the mount (new character codes from free)."""
    m = MOUNTS[style]
    for j in range(3):
        wk = list(s.glyph(s.code[ceil_row][c0 + j]))
        for ln in (0, 1):
            wk[6 + ln] = sum(int(m[ln][4 * j + k].replace(".", "0")) << (6 - 2 * k) for k in range(4))
        n = free.pop(); s.extra[n] = wk; s.put(ceil_row, c0 + j, n)
        top = [m[2 + ln][4 * j:4 * j + 4] for ln in range(3)] + BODY_TOP
        g = [sum(int(r[k].replace(".", "0")) << (6 - 2 * k) for k in range(4)) for r in top]
        n = free.pop(); s.extra[n] = g; s.put(ceil_row + 1, c0 + j, n)

def room_colour(boss, level, prim, sec, skin, mount_style=None):
    """The boss's own colours on just his 3 rows (PF1 -> his secondary,
    PF2 -> his primary), his skin from player 3; the machines hang from
    each level's ceiling, above his rows, in their own colours. The side
    walls on the 3 rows above each floor use a steel-only wall character
    (no PF1), so his secondary colour doesn't show on them."""
    rows, sizes = base_rows(0)
    fl = floors(sizes, 0)
    firsts = [1, 1 + sizes[0] + 1, 1 + sizes[0] + sizes[1] + 2]
    top = fl[level] // 8 - 3
    s = Screen(rows, dict(STD), [(top, {"PF1": sec, "PF2": prim}),
                                 (top + 3, {"PF1": STD["PF1"], "PF2": STD["PF2"]})])
    used = {s.code[r][c] & 0x7F for r in range(24) for c in range(40)}
    free = [c for c in range(64, 128) if c not in used and c not in (110, 111, 112)]
    wall0 = {}
    for k in range(3):
        for r in range(fl[k] // 8 - 3, fl[k] // 8):
            for c in (0, 39):
                code = s.code[r][c]
                if code not in wall0:
                    g = s.glyph(code)
                    n = free.pop()                    # same wall, value 2 -> 1
                    s.extra[n] = [sum(((1 if v == 2 else v) << (6 - 2 * j))
                                      for j, v in enumerate([(b >> (6 - 2 * j)) & 3 for j in range(4)])) for b in g]
                    wall0[code] = n
                s.put(r, c, wall0[code])
        machine(s, firsts[k] + 2, 33)                 # hung from the ceiling
        if mount_style:
            mount(s, firsts[k] - 1, 33, mount_style, free)
    who = ["Jake", "Ace", "Max"]
    for k in range(3):
        s.hero(28 + 6 * k, fl[k] - 20, who[k], "idle" if k != level else "aim")
    art = TERROR_C if boss == "terror" else HACKER_C
    pf = [r.translate(str.maketrans(".gnrts", "022330")) for r in art]
    s.art(top, 18, pf, 64)
    s.p3.append((18 * 4, top * 8, [r.translate(str.maketrans("gnrt", "....")) for r in art], skin))
    return s

s = room_colour("terror", 1, 0x32, 0x06, 0x2A)
shots.append(("mock7_terror_colours.png", label(status(s.render(), "TERROR", 0.62, 0x32),
              "7. Doc Terror in his own colours: crimson, dark grey, skin",
              "Crimson and grey only on the 3 screen rows he stands on (they move with him when he teleports); "
              "his skin is a sprite. The machines hang from the ceilings, above those rows, and keep their colours.")))
s = room_colour("hacker", 0, 0xA6, 0x82, 0x2A)
shots.append(("mock8_hacker_colours.png", label(status(s.render(), "HACKER", 0.80, 0xA6),
              "8. Hacker in his own colours: turquoise, navy, skin",
              "Same method. Bald head, bare chest and arm from the skin sprite; the big fist and drill on his left.")))
def zoom(im, box, k=3):
    return im.crop(box).resize(((box[2] - box[0]) * k, (box[3] - box[1]) * k), Image.NEAREST)

full = {}
for st in ("hangers", "pylon"):
    full[st] = room_colour("terror", 1, 0x32, 0x06, 0x2A, st).render()
box = (29 * 4 * SX, 15 * 8 * SY, 40 * 4 * SX, 24 * 8 * SY)          # middle level, right end
zs = [zoom(full[st], box) for st in ("hangers", "pylon")]
cmp_ = Image.new("RGB", (zs[0].width * 2 + 30, zs[0].height), (24, 24, 32))
cmp_.paste(zs[0], (0, 0)); cmp_.paste(zs[1], (zs[0].width + 30, 0))
shots.append(("mock9_mounts_close.png", label(cmp_, "9. How the machines are fixed to the ceiling (3x close-up)",
              "Left: twin hangers bolted to a plate under the walkway above. Right: one central pylon on a plate. "
              "Both fit in the space the machine already uses - no level gets taller.")))
shots.append(("mock10_mounts_room.png", label(status(full["hangers"], "TERROR", 0.62, 0x32),
              "10. The twin hangers in the whole room",
              "Same room as mock 7; the machine's body is 3 lines shorter on top to make room for its mount.")))
for name, im in shots:
    im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "mockups", name))
print([n for n, _ in shots])
