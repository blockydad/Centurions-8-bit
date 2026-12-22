#!/usr/bin/env python3
"""The breach-and-hub cut scene as the cartridge would draw it (Josh,
2026-12-22: mock-ups first; after Crystal, a mock-up must show what the
hardware really draws, not the idea of it).

    python3 tools/cutscene/cut_hw.py  ->  docs/mockups/cuthw_*.png, cuthw_board.png

Each scene from cutscene_mockups.py (the look Josh approved) goes through
the hardware's rules, and what can't be drawn is reported, not hidden:

- scenery: ANTIC mode 4, character rows of 8 lines. Per row (a DLI per
  row): 5 colour registers - BAK, PF0, PF1, PF2, PF3. In each 4-pixel cell:
  BAK, PF0, PF1 and either PF2 or PF3 (PF3 through an inverse character).
  A pixel that can't get its colour takes the nearest the cell has - and is
  counted (it should be 0).
- characters: every different 4 x 8 cell is a character; one set holds 128
  (inverse ones are free). Counted per frame.
- sprites: 4 players and the 4 missiles (joined, a 5th player). Each
  Centurion is 3 layers (outline, armour, skin), each a player; a player can
  serve another layer lower down if they are a line apart (a DLI moves it
  and recolours it). The layers and beams are packed into the 5; a frame
  that needs more is reported.
- text: captions in ANTIC 2 (40 columns) at the bottom: on black, its
  letters can only be white or grey (their hue comes from the background).
  The countdown: ANTIC 6 (20 columns, big letters, any colour) - so it can
  be red on black.
"""
import os
import sys
import itertools
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw
import cutscene_mockups as C

rgb, FRAMES, HC, W, H, CAP_ROW = C.rgb, C.FRAMES, C.HC, C.W, C.H, C.CAP_ROW
TIMER_ROWS = 8                       # the countdown: one ANTIC 6 line at the top


def luma_dist(a, b):
    ra, rb = np.array(rgb(a), float), np.array(rgb(b), float)
    return float(((ra - rb) ** 2).sum())


def reduce_band(blk):
    """One character row: pick the registers and fit each cell. Returns the
    drawn row, the registers (BAK, PF0..PF3) and the pixels that changed."""
    vals, counts = np.unique(blk, return_counts=True)
    order = [int(v) for v, _ in sorted(zip(vals, counts), key=lambda t: -t[1])]
    cols = order[:5]
    cells = [set(int(v) for v in np.unique(blk[:, x:x + 4])) for x in range(0, W, 4)]
    best = None
    # which two of the colours are PF2 / PF3 (never in one cell together)
    for p2, p3 in itertools.permutations(cols + [None], 2):
        if p2 is None and p3 is not None:
            continue
        base = [c for c in cols if c not in (p2, p3)]
        if len(base) > 3:
            continue
        bad = 0
        for s in cells:
            ok = set(base) | {p2}
            ok2 = set(base) | {p3}
            if not (s <= ok or s <= ok2):
                bad += len(s - (ok if len(s - ok) <= len(s - ok2) else ok2))
        if best is None or bad < best[0]:
            best = (bad, base, p2, p3)
    _, base, p2, p3 = best
    out = blk.copy()
    changed = 0
    for i, s in enumerate(cells):
        x = i * 4
        a, b = set(base) | ({p2} - {None}), set(base) | ({p3} - {None})
        allow = a if len(s - a) <= len(s - b) else b
        for yy in range(blk.shape[0]):
            for xx in range(x, x + 4):
                v = int(blk[yy, xx])
                if v not in allow:
                    out[yy, xx] = min(allow, key=lambda c: luma_dist(c, v))
                    changed += 1
    regs = (base + [None] * 3)[:3] + [p2, p3]
    return out, regs, changed


def hardware(scene):
    """The scene as drawn, plus a report."""
    a = np.asarray(scene.pf).astype(int).copy()
    top = TIMER_ROWS if scene.timer else 0
    changed, glyphs = 0, set()
    sets, cur = 1, set()                           # (sets: switched per row by the DLI)
    for y in range(top, CAP_ROW, 8):
        blk, regs, n = reduce_band(a[y:y + 8])
        a[y:y + 8] = blk
        changed += n
        for x in range(0, W, 4):
            cell = blk[:, x:x + 4]
            # a character: which register each pixel uses (BAK=0, PF0..2=1..3;
            # PF3 is PF2's pattern in an inverse cell)
            idx = []
            for v in cell.flatten():
                v = int(v)
                k = regs.index(v) if v in regs else 0
                idx.append(min(k, 3) if k < 4 else 3)
            glyphs.add(tuple(idx))
        row_g = {tuple(min(regs.index(int(v)) if int(v) in regs else 0, 3) for v in blk[:, x:x + 4].flatten())
                 for x in range(0, W, 4)}
        if len(cur | row_g) > 128:
            sets, cur = sets + 1, set(row_g)
        else:
            cur |= row_g
    # sprites: (start, end, name) spans packed into 5 players
    spans = []
    for x, y, fr, who, mir in scene.heroes:
        for k, layer in enumerate("ogs"):
            rows = [i for i, r in enumerate(fr) if layer in r]
            if rows:
                spans.append((y + rows[0], y + rows[-1], f"{who}:{layer}"))
    beams = {}
    for x, y, rows, col in scene.sprites:
        beams.setdefault(x, []).append(y)
    for x, ys in beams.items():
        spans.append((min(ys), max(ys), f"beam@{x}"))
    players = []                                   # each: last line used
    over = []
    for s0, s1, name in sorted(spans):
        for i, last in enumerate(players):
            if last + 1 < s0:                      # a free line between
                players[i] = s1
                break
        else:
            if len(players) < 5:
                players.append(s1)
            else:
                over.append(name)
    return a, {"changed_pixels": changed, "characters": len(glyphs), "sets": sets,
               "players_needed": len(players) + len(over), "over": over}


def render(scene, a, title, report):
    SX, SY = 4, 2
    im = Image.new("RGB", (W * SX, H * SY))
    px = im.load()
    lut = {}
    for y in range(H):
        for x in range(W):
            v = int(a[y, x])
            c = lut.setdefault(v, rgb(v))
            for dy in range(SY):
                for dx in range(SX):
                    px[x * SX + dx, y * SY + dy] = c
    d = ImageDraw.Draw(im)
    for x, y, rows, col in scene.sprites:
        for ly, row in enumerate(rows):
            for k, ch in enumerate(row):
                if ch != ".":
                    x0, y0 = (x + k) * SX, (y + ly) * SY
                    d.rectangle([x0, y0, x0 + SX - 1, y0 + SY - 1], fill=rgb(col))
    for x, y, fr, who, mir in scene.heroes:
        cols = HC[who]
        for ly, row in enumerate(fr):
            row = row[::-1] if mir else row
            for k, ch in enumerate(row):
                if ch in "ogs":
                    x0, y0 = (x + k) * SX, (y + ly) * SY
                    d.rectangle([x0, y0, x0 + SX - 1, y0 + SY - 1], fill=rgb(cols["ogs".index(ch)]))
    font = C._FONT
    if font is None:
        from a8 import Atari
        at = Atari()
        at.run(120)
        font = C._FONT = list(bytes(at.mem(0x2400, 1024)))

    def glyph(ch):
        o = ord(ch)
        code = o - 32 if 32 <= o < 96 else o
        return font[code * 8:code * 8 + 8]

    if scene.caption:
        ls = textwrap.wrap(scene.caption, 40, break_on_hyphens=False)
        ls = ([""] + ls if len(ls) == 1 else ls)[:2]
        d.rectangle([0, CAP_ROW * SY, W * SX - 1, H * SY - 1], fill=rgb(0))
        for i, t in enumerate(ls):
            for col, ch in enumerate(t.center(40)):
                g = glyph(ch)
                for yy in range(8):
                    for k in range(8):
                        if g[yy] & (0x80 >> k):
                            x0 = (col * 8 + k) * SX // 2
                            y0 = (CAP_ROW + 8 * i + yy) * SY
                            d.rectangle([x0, y0, x0 + SX // 2 - 1, y0 + SY - 1], fill=rgb(0x0E))
    if scene.timer:                                # ANTIC 6: 20 columns, 8 lines, red
        d.rectangle([0, 0, W * SX - 1, TIMER_ROWS * SY - 1], fill=rgb(0))
        for col, ch in enumerate(scene.timer.center(20)):
            g = glyph(ch)
            for yy in range(8):
                for k in range(8):
                    if g[yy] & (0x80 >> k):
                        x0 = (col * 8 + k) * SX
                        y0 = yy * SY
                        d.rectangle([x0, y0, x0 + SX - 1, y0 + SY - 1], fill=rgb(0x36))
    out = Image.new("RGB", (im.width, im.height + 56), (24, 24, 32))
    out.paste(im, (0, 0))
    dd = ImageDraw.Draw(out)
    dd.text((10, im.height + 8), title, fill=(235, 235, 235))
    ok = report["changed_pixels"] == 0 and not report["over"] and report["sets"] <= 2
    note = (f"hardware: {report['characters']} characters ({report['sets']} set{'s' if report['sets'] > 1 else ''}),"
            f" {report['players_needed']} of 5 players"
            + ("" if report["changed_pixels"] == 0 else f", {report['changed_pixels']} px recoloured")
            + ("" if not report["over"] else f", too many sprites: {report['over']}"))
    dd.text((10, im.height + 30), note, fill=(150, 220, 150) if ok else (240, 150, 120))
    return out


# --- the beats (Josh, 2026-12-18), on the approved scenery ----------------

def beat_beam_in():
    s = C.Scene()
    C.outside(s)
    for (x, y) in ((28, 70), (44, 96), (60, 124)):
        C.beam(s, x, 0, y + 20)
    s.caption = "POWER XTREME!"
    return s


def beat_beam_land():
    s = C.Scene()
    C.outside(s)
    s.hero(28, 70, "Jake")
    C.beam(s, 44, 94, 116, phase=3)
    s.hero(44, 96, "Ace", "blank")
    C.beam(s, 60, 104, 144, phase=3)
    return s


def beat_charge():
    s = C.Scene()
    C.outside(s)
    s.hero(28, 70, "Jake")
    s.hero(52, 96, "Ace")
    s.hero(96, 118, "Max", "charge")
    return s


def beat_breach():
    s = C.Scene()
    C.outside(s, broken=True)
    s.hero(40, 66, "Jake", "walk1")
    s.hero(60, 92, "Ace", "walk2")
    s.hero(116, 118, "Max", "idle")
    return s


def hub_scene(alarm, timer):
    s = C.Scene()
    C.hub(s, alarm=alarm)
    s.timer = timer
    return s


def beat_alarm():
    s = hub_scene(1, "15:00")
    s.hero(84, 106, "Jake")
    s.hero(52, 128, "Ace")
    s.hero(100, 152, "Max", "idle", mirror=True)
    s.caption = "SELF-DESTRUCT SEQUENCE ACTIVATED"
    return s


def beat_max1():
    s = hub_scene(0, "14:58")
    s.hero(84, 106, "Jake")
    s.hero(52, 128, "Ace")
    s.hero(100, 152, "Max", "idle", mirror=True)
    s.caption = "MAX: The fortress was set to self-destruct!"
    return s


def beat_jake():
    s = hub_scene(1, "14:55")
    s.hero(84, 106, "Jake", "idle", mirror=True)
    s.hero(52, 128, "Ace")
    s.hero(100, 152, "Max", "idle", mirror=True)
    s.caption = "JAKE: It's a trap!"
    return s


def beat_max2():
    s = hub_scene(0, "14:53")
    s.hero(84, 106, "Jake")
    s.hero(52, 128, "Ace")
    s.hero(100, 152, "Max", "idle", mirror=True)
    s.caption = "MAX: We don't have a choice! We have to finish this."
    return s


def beat_max3():
    s = hub_scene(1, "14:50")
    s.hero(84, 106, "Jake")
    s.hero(52, 128, "Ace")
    s.hero(100, 152, "Max", "idle", mirror=True)
    s.caption = "MAX: Let's find Doc Terror before time runs out!"
    return s


def beat_ace_wave():
    s = hub_scene(0, "14:46")
    s.hero(22, 92, "Ace", "wave")
    s.hero(84, 120, "Jake")
    s.hero(100, 152, "Max", "idle", mirror=True)
    s.caption = "ACE: See you guys when this is all over!"
    return s


def beat_high_five():
    s = hub_scene(1, "14:42")
    s.hero(74, 122, "Jake", "shoot")                # Jake's hand out, Max's up: they meet
    s.hero(82, 128, "Max", "wave", mirror=True)     #  at x 81-82, row 129 (6 rows apart, so
                                                    #  their skin layers share a player)
    return s


def beat_doors():
    s = hub_scene(0, "14:39")
    s.hero(88, 98, "Jake", "walk1")
    s.hero(124, 112, "Max", "walk2")
    return s


BEATS = [
    ("cuthw_01_beam_in.png", beat_beam_in, "1. The beam-in: rainbow beams from the top of the screen"),
    ("cuthw_02_land.png", beat_beam_land, "2. The beams shrink down to them as they appear"),
    ("cuthw_03_charge.png", beat_charge, "3. Max charges the hub's cracked wall"),
    ("cuthw_04_breach.png", beat_breach, "4. The wall gives; they head in"),
    ("cuthw_05_alarm.png", beat_alarm, "5. Inside the hub: alarm (red flashing, siren), countdown"),
    ("cuthw_06_max1.png", beat_max1, "6. Max works it out"),
    ("cuthw_07_jake.png", beat_jake, "7. Jake"),
    ("cuthw_08_max2.png", beat_max2, "8. Max (1/2)"),
    ("cuthw_09_max3.png", beat_max3, "9. Max (2/2)"),
    ("cuthw_10_ace.png", beat_ace_wave, "10. Ace at his door, turns and waves - then through"),
    ("cuthw_11_high_five.png", beat_high_five, "11. Max and Jake high-five"),
    ("cuthw_12_doors.png", beat_doors, "12. They run to their doors; play starts with Ace's door slam"),
]


if __name__ == "__main__":
    shots = []
    for name, make, title in BEATS:
        s = make()
        a, rep = hardware(s)
        im = render(s, a, title, rep)
        im.save(os.path.join(ROOT, "docs", "mockups", name))
        shots.append(im)
        print(name, rep)
    cols = 3
    w, h = shots[0].size
    board = Image.new("RGB", (cols * w // 2, ((len(shots) + cols - 1) // cols) * h // 2), (24, 24, 32))
    for i, im in enumerate(shots):
        board.paste(im.resize((w // 2, h // 2), Image.NEAREST), ((i % cols) * w // 2, (i // cols) * h // 2))
    board.save(os.path.join(ROOT, "docs", "mockups", "cuthw_board.png"))
