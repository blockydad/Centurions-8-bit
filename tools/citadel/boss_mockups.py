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
for name, im in shots:
    im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "mockups", name))
print([n for n, _ in shots])
