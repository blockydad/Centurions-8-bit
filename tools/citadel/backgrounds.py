"""Background textures for Dominion rooms (scenery only: never solid).

Josh, after v11: a perfectly regular grid of specks makes the player ask
"what is this surface?" - so every style here is irregular, laid out from a
fixed seed (the same room always looks the same).

Each style gives glyphs (index -> 8 rows of 4 pixels, digits as in
make_assets.char) and code(r, c) -> screen code for an open-air cell.
Pixel digits: 0 black, 1 PF0 steel blue, 2 PF1 ice, 3 PF2 - red, or the
room's machinery grey where it has rock, lifts or wall guns (v61).
Glyph indices: panels 32..39, rock 48..64 (fixed sets shared by all
rooms; only the layout differs room to room, by seed).
"""
import random

INVERSE = 0x80
E = "0000"


def _dist_to_border(room, r, c):
    return min(r, c, len(room) - 1 - r, len(room[0]) - 1 - c)


# --------------------------------------------------------------------------
# A: bulkhead panels of varied sizes, staggered row to row; faint dotted
# seams, a rivet at each panel's top-left corner
def panels(room, seed=7, base=32):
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
        glyphs[base + v] = g

    def code(r, c):
        return base + right[r][c] + 2 * bottom[r][c] + 4 * corner[r][c]
    return glyphs, code


# --------------------------------------------------------------------------
# B: raw rock - the base is cut into the mountain. Specks of grey and steel
# in clumps, denser near the room's border, thinning towards the middle,
# with the odd crack.
SPECKS = {
    # single specks and small horizontal clumps only - no diagonal runs
    # (Josh, v12: the larger diagonal bits read as glitches)
    1: [[E, E, "0100", E, E, E, "0003", E], [E, "3000", E, E, E, E, E, "0010"],
        [E, E, E, E, "0030", E, E, E], [E, E, E, "1000", E, E, E, E]],
    2: [["0100", E, E, E, "0003", E, E, E], [E, "0030", E, E, E, E, "1000", E],
        [E, E, "3000", E, E, "0010", E, E], ["0001", E, E, E, E, E, "0300", E]],
    3: [["0310", E, E, E, "1000", E, E, "0003"], [E, "1300", E, E, E, "0001", E, "0100"],
        ["0003", E, E, "0130", E, E, E, "1000"], [E, "0010", E, E, "3100", E, E, E]],
    4: [["0310", E, "1000", E, "0013", E, "0100", E], [E, "1300", E, "0001", E, "0310", E, "3000"],
        ["1000", E, "0130", E, E, "3100", E, "0010"], [E, "0031", E, "1300", E, E, "0103", E]],
}


def rock(room, seed=11, base=48):
    rng = random.Random(seed)
    glyphs = {base: [E] * 8}
    idx = {}
    n = base + 1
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
        return base if g is None else g       # (v61: not inverse - its grey is
    return glyphs, code                       #  PF2, the room's machinery grey)


# (Conduits were tried and dropped: long horizontal pipes read as platforms.)
# (Rock giving way to panels was tried and dropped: Josh found the mix odd.)
STYLES = {"panels": panels, "rock": rock}
