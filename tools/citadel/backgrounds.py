"""Background textures for Dominion rooms (scenery only: never solid).

Josh, after v11: a perfectly regular grid of specks makes the player ask
"what is this surface?" - so every style here is irregular, laid out from a
fixed seed (the same room always looks the same).

Each style gives glyphs (index -> 8 rows of 4 pixels, digits as in
make_assets.char) and code(r, c) -> screen code for an open-air cell.
Pixel digits: 0 black, 1 PF0 steel blue, 2 PF1 ice, 3 PF2 red - or grey
(PF3) in glyphs used with the inverse bit ($80).
Glyph indices 32..95 are reserved for backgrounds.
"""
import random

INVERSE = 0x80
BASE = 32
E = "0000"


def _dist_to_border(room, r, c):
    return min(r, c, len(room) - 1 - r, len(room[0]) - 1 - c)


# --------------------------------------------------------------------------
# A: bulkhead panels of varied sizes, staggered row to row; faint dotted
# seams, a rivet at each panel's top-left corner
def panels(room, seed=7):
    rng = random.Random(seed)
    rows, cols = len(room), len(room[0])
    right = [[False] * cols for _ in range(rows)]
    bottom = [[False] * cols for _ in range(rows)]
    corner = [[False] * cols for _ in range(rows)]
    r = 1
    while r < rows - 1:
        h = rng.choice([2, 3, 3, 4])
        c = 1
        while c < cols - 1:
            w = rng.choice([3, 4, 5, 6, 7, 8])
            for rr in range(r, min(r + h, rows - 1)):
                for cc in range(c, min(c + w, cols - 1)):
                    right[rr][cc] = cc == min(c + w, cols - 1) - 1
                    bottom[rr][cc] = rr == min(r + h, rows - 1) - 1
            corner[r][c] = True
            c += w
        r += h
    glyphs = {}
    for v in range(8):
        rt, bt, cn = v & 1, v & 2, v & 4
        g = [E] * 8
        if rt:
            g = [row[:3] + ("1" if i % 2 == 0 else "0") for i, row in enumerate(g)]
        if bt:
            g[7] = "1010" if not rt else "1011"
        if cn:
            g[1] = "0" + "1" + g[1][2:]
        glyphs[BASE + v] = g

    def code(r, c):
        return BASE + right[r][c] + 2 * bottom[r][c] + 4 * corner[r][c]
    return glyphs, code


# --------------------------------------------------------------------------
# B: raw rock - the base is cut into the mountain. Specks of grey and steel
# in clumps, denser near the room's border, thinning towards the middle,
# with the odd crack.
SPECKS = {
    1: [[E, E, "0100", E, E, E, "0003", E], [E, "3000", E, E, E, E, E, "0010"],
        [E, E, E, E, "0030", E, E, E], [E, E, E, "1000", E, E, E, E]],
    2: [["0100", E, E, E, "0003", E, E, E], [E, "0030", E, E, E, E, "1000", E],
        [E, E, "3000", E, E, "0010", E, E], ["0001", E, E, E, E, E, "0300", E]],
    3: [["0300", "0010", E, E, "1003", E, E, "0100"], ["1000", E, "0130", E, E, E, "3001", E],
        [E, "0103", E, "1000", E, "0030", E, E], ["0010", E, E, "3100", E, E, "0001", E]],
    4: [["0310", "1003", "0100", E, "3001", "0130", E, "1000"],   # a crack
        ["0013", "0130", "1300", "3000", E, "0001", "0030", E],
        ["1030", E, "0131", "0010", "0300", E, "1003", "0130"],
        ["3100", "0310", "0031", "0003", E, "1000", "0310", E]],
}


def rock(room, seed=11):
    rng = random.Random(seed)
    glyphs = {BASE: [E] * 8}
    idx = {}
    n = BASE + 1
    for d, variants in SPECKS.items():
        for i, g in enumerate(variants):
            glyphs[n] = g
            idx[d, i] = n
            n += 1
    level = {}
    for r in range(len(room)):
        for c in range(len(room[0])):
            dist = _dist_to_border(room, r, c)
            p = max(0.08, 0.9 - 0.12 * dist)          # density falls off inwards
            if rng.random() > p:
                level[r, c] = None
            else:
                d = 1 + min(3, int(rng.random() * 4 * p + (0.6 if dist < 3 else 0)))
                level[r, c] = idx[d, rng.randrange(4)]

    def code(r, c):
        g = level[r, c]
        return BASE if g is None else INVERSE | g
    return glyphs, code


# --------------------------------------------------------------------------
# C: rock near the border giving way to bulkhead panels inside - the
# fortress built into the mountain
def mixed(room):
    pg, pcode = panels(room)
    rg, rcode = rock(room)
    shift = 16                                         # move rock glyphs after the panels'
    glyphs = dict(pg)
    for i, g in rg.items():
        glyphs[i + shift] = g
    rng = random.Random(3)
    edge = {}
    for r in range(len(room)):
        for c in range(len(room[0])):
            edge[r, c] = _dist_to_border(room, r, c) + rng.choice([-1, 0, 0, 1])

    def code(r, c):
        if edge[r, c] <= 3:
            k = rcode(r, c)
            return (k & INVERSE) | ((k & 0x7F) + shift)
        return pcode(r, c)
    return glyphs, code


# (Conduits were tried and dropped: long horizontal pipes read as platforms.)
STYLES = {"panels": panels, "rock": rock, "mixed": mixed}
