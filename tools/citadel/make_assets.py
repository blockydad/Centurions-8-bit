"""Generate the Terror Citadel test room and Jake's sprite as ca65 source.

Output: build/gen/citadel_assets.inc, build/gen/citadel_charset.inc
        previews/citadel_room.png and previews/jake_frames.png (art previews)

Coordinates (shared by everything, see CLAUDE.md "one coordinate system"):
  x: 0..159 in ANTIC mode-4 pixels (1 color clock each); sprite HPOS = 48 + x
  y: 0..191 in scanlines from the top of the playfield
  A room cell (character) is 4 px wide and 8 px tall: col = x / 4, row = y / 8.
Room maps live in tools/citadel/rooms.py.
"""
import os
import sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rooms import (ROOMS, START_ROOM, START_SPAWN, EV_W, SOLID_CELLS, JM_HP, CHG_V, CHG_CD, CHALLENGES,
                   door_rows,  # noqa: E402
                   FLOOR_ROW, HEROES, ARRIVE, ARRIVE_Y, START)
import backgrounds  # noqa: E402
from sfx import EFFECTS, LIFT_HUM, DRONE_HUM, SENTRY_WHINE  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "build", "gen")
os.makedirs(OUT, exist_ok=True)


# Mode-4 characters: 8 bytes, each byte = 4 pixels x 2 bits.
# 0 = background (black), 1 = PF0 (steel blue), 2 = PF1 (ice highlight),
# 3 = PF2 (hot accent: warning lights) - or PF3 (grey) when the screen code
# has its high bit set ("inverse": rock and the lift pipe).
def char(rows):
    out = []
    for r in rows:
        b = 0
        for ch in r:
            b = (b << 2) | int(ch)
        out.append(b)
    return out


# Dominion look (Josh, after v10): riveted steel plates and grating in cold
# steel blue and ice, dark rock where the base meets the mountain, one hot
# accent for warning lights. Same room layout and solidity as before.
PLATE = ["2222",                 # riveted steel plate ('#', 'x')
         "2111",
         "2101",
         "2111",
         "2111",
         "2111",
         "2111",
         "0000"]
GRATE = ["2222",                 # walkway top ('='): lit edge, open grating
         "1111",
         "1010",
         "1111",
         "1010",
         "1111",
         "0000",
         "0000"]
GRATE_END_L = ["3322", "3311"] + GRATE[2:]       # red light marks each end
GRATE_END_R = ["2233", "1133"] + GRATE[2:]
# rock (inverse): dark, mostly black, grey and steel-blue speckle
ROCK_A = ["0300", "3110", "0013", "1001", "0130", "1003", "3010", "0130"]
ROCK_B = ["1003", "0130", "3001", "0310", "1000", "0131", "0300", "3011"]
# background texture: irregular styles in backgrounds.py (Josh, after v11:
# the regular grid read as "what is this surface?"). Each room names its
# style in rooms.py by how deep into Dominion it is; CITADEL_BG overrides
# all rooms' style (for previews only).
BG_OVERRIDE = os.environ.get("CITADEL_BG")
BG_GLYPHS, BG_CODE = {}, []
for _i, _room in enumerate(ROOMS):
    _g, _code = backgrounds.STYLES[BG_OVERRIDE or _room["background"]](_room["map"], seed=7 + 31 * _i)
    for _k, _v in _g.items():                        # glyph sets are fixed per style
        assert BG_GLYPHS.setdefault(_k, _v) == _v
    BG_CODE.append(_code)
assert all(32 <= i < 96 for i in BG_GLYPHS)

# glyph index -> char; screen code = index, or index | $80 for inverse
GLYPHS = {0: char(["0000"] * 8),          # plain black (the lift shaft)
          1: char(PLATE), 2: char(GRATE), 3: char(PLATE),
          24: char(GRATE_END_L), 25: char(GRATE_END_R),
          26: char(ROCK_A), 27: char(ROCK_B)}
GLYPHS.update({i: char(g) for i, g in BG_GLYPHS.items()})
# energy barrier across a barred door: red bars flickering between bright
# and dark (solid while the room is unsolved; the 6502's Probe asks
# 'locked' for this code instead of solid_tab)
BARRIER = 28
GLYPHS[BARRIER] = char(["0300", "0300", "3330", "0300", "0300", "0333", "0300", "0300"])
# ...and its dissolve once the room is done (Josh, v19): thinner and
# thinner, then gone (stages 29, 30, 31)
GLYPHS[29] = char(["0300", "0000", "3030", "0300", "0000", "0303", "0300", "0000"])
GLYPHS[30] = char(["0000", "0300", "0000", "0000", "0300", "0000", "0003", "0000"])
GLYPHS[31] = char(["0000", "0000", "0000", "0300", "0000", "0000", "0000", "0000"])
# A hero's shield (v57; Josh after v56: a clearer line round him): a thin
# outline round his 8 x 20 - a rounded box 12 px wide and 23 lines tall -
# drawn with three missiles (the fifth player: PF3, the laser yellow
# while it shows): M1 its left side (x 0-1), M0 its right side (x 10-11),
# M2 at quad width its top and bottom lines (x 2-9). Drawn as dashes that
# march round it every 4 frames (sides a line at a time; the top and bottom
# in 4-px halves, M2's two bits). SH_MTAB: per march phase, each line's
# missile bits.
SH_W, SH_H = 12, 23


def _shield_mtab():
    out = []
    for ph in range(4):
        # the sides, in order round it (clockwise): (line, bit)
        right = [(1, 0x02)] + [(y, 0x01) for y in range(2, 21)] + [(21, 0x02)]
        left = [(21, 0x04)] + [(y, 0x08) for y in range(20, 1, -1)] + [(1, 0x04)]
        rows = [0] * SH_H
        for n, (y, bit) in enumerate(right + left):
            if (n - ph) % 4 < 2:
                rows[y] |= bit
        # top: left half, right half; bottom: right half, left half
        for k, (y, bit) in enumerate([(0, 0x20), (0, 0x10), (22, 0x10), (22, 0x20)]):
            if (k + ph // 2) % 2 == 0:
                rows[y] |= bit
        out += rows
    return out


SH_MTAB = _shield_mtab()
# a cracked plate ('C'): Jake's ground slam breaks it (solid until then; the
# 6502's Probe asks 'rbroke' for this code). A plate split by dark cracks,
# a red glint in one (the warning colour: "this gives").
CRACKED = 22
GLYPHS[CRACKED] = char(["2202", "2101", "2011", "0130", "2101", "1011", "2110", "0000"])
# the jammer (v65, Josh: a machine plain to see, background characters,
# with blinking lights of a couple of colours): a 3 x 3 box of steel - a
# vented top and base (JAM_V), a panel of lights between: yellow (JAM_Y,
# its cells inverse: PF3) and white-grey (JAM_W: PF2, the room's light
# grey). The lights blink by turns: their glyphs rewritten in the
# character set (jam_on / jam_off; Jam, src/jam.s). Codes 46, 47, 127 were
# the last free ones.
JAM_Y, JAM_W, JAM_V = 110, 111, 112   # (v68: the jammer room's own characters -
                                      #  127 is the shutter now)
# (v65 second look: in the room's light grey - the guns' colour, enemy
# machinery - so it isn't taken for wall plating; round lamps in a dark
# panel between grey vented top and base)
JAM_V_ROWS = ["3333", "3333", "3003", "3333", "3003", "3333", "3333", "0000"]
JAM_LIT = ["1111", "0330", "3333", "3333", "3333", "0330", "0000", "1111"]
JAM_OFF = [r.replace("3", "1") for r in JAM_LIT]

# a shut back door (v68: 'D' cells): a heavy shutter - steel and ice ribs,
# a band of the room's accent colour (PF2) across each cell
SHUT = 127
GLYPHS[SHUT] = char(["1221", "1221", "1221", "3333", "1221", "1221", "1221", "1111"])
JAM_CELLS = [[JAM_V, JAM_V, JAM_V],
             [JAM_Y | 0x80, JAM_W, JAM_Y | 0x80],
             [JAM_V, JAM_V, JAM_V]]

# The jammer room's own characters (v66): the room shows its own copy of
# the character set (CHARRAM2, src/jam.s), with these in place of the
# lifts' (codes 72 on; a jammer room has no lifts). The machine's shield
# (Josh: thin, animated, like the energy door; dissolving as it does): a
# yellow line one pixel wide round the machine (inverse cells: PF3), 8
# shapes - sides, top, bottom, corners - in 4 stages (whole, then thinner
# as it dissolves); the pole it hangs from (ice and steel), and the pole
# where the shield's top crosses it.
JSH = 72
SH_SHAPES = {
    "L":  ["0030", "0030", "0003", "0030", "0030", "0300", "0030", "0030"],
    "R":  ["0300", "0300", "3000", "0300", "0300", "0030", "0300", "0300"],
    "T":  ["0000", "0000", "0000", "0000", "0000", "0030", "3303", "0000"],
    "B":  ["0000", "3303", "0030", "0000", "0000", "0000", "0000", "0000"],
    "TL": ["0000", "0000", "0000", "0000", "0000", "0000", "0033", "0030"],
    "TR": ["0000", "0000", "0000", "0000", "0000", "0000", "3300", "0300"],
    "BL": ["0030", "0033", "0000", "0000", "0000", "0000", "0000", "0000"],
    "BR": ["0300", "3300", "0000", "0000", "0000", "0000", "0000", "0000"],
}
SH_ORDER = ["L", "R", "T", "B", "TL", "TR", "BL", "BR"]
POLE_ROWS = ["0220", "0110", "0220", "0220", "0110", "0220", "0220", "0110"]
MOUNT_ROWS = ["2222", "1111", "0220", "0110", "0220", "0220", "0110", "0220"]
CROSS_ROWS = [p if k != 6 else "3223" for k, p in enumerate(POLE_ROWS)]   # the shield's top through it
CROSS_ROWS[5] = "0220"


def _thin(rows, k):
    """Stage k of the shield's dissolve (0: whole): fewer pixels each stage."""
    return ["".join(ch if ch != "3" or (r * 3 + c * 5 + r * c) % 4 >= k else "0"
                    for c, ch in enumerate(row)) for r, row in enumerate(rows)]


JAM_OVL = {}
for _s in range(4):
    for _k, _nm in enumerate(SH_ORDER):
        JAM_OVL[JSH + 8 * _s + _k] = char(_thin(SH_SHAPES[_nm], _s))
JPX = JSH + 32                      # the pole through the shield, stages 0-3
for _s in range(4):
    JAM_OVL[JPX + _s] = char(_thin(CROSS_ROWS, _s))
JPOLE, JMOUNT = JPX + 4, JPX + 5
JAM_OVL[JPOLE] = char(POLE_ROWS)
JAM_OVL[JMOUNT] = char(MOUNT_ROWS)
JAM_OVL[JAM_Y] = char(JAM_LIT)                 # (v68: the machine's too)
JAM_OVL[JAM_W] = char(JAM_OFF)
JAM_OVL[JAM_V] = char(JAM_V_ROWS)
assert sorted(JAM_OVL) == list(range(JSH, JAM_V + 1)) and JAM_V < 116   # (lifts' codes: 72-115)


def jam_layout(room):
    """The jammer room's special cells: (row, col) -> (code in the map, what
    it is: 'm' machine, 'p' pole, 'x' pole through the shield, or a shield
    shape index 0-7)."""
    jm = room.get("jammer")
    if not jm:
        return {}
    R, C = jm["row"], jm["col"]
    out = {}
    for dr in range(3):
        for dc in range(3):
            out[(R + dr, C + dc)] = (JAM_CELLS[dr][dc], "m")
    for r in range(1, R - 1):
        out[(r, C + 1)] = (JMOUNT if r == 1 else JPOLE, "p")
    out[(R - 1, C + 1)] = (JPX | 0x80, "x")
    sh = {(R - 1, C - 1): "TL", (R - 1, C): "T", (R - 1, C + 2): "T", (R - 1, C + 3): "TR",
          (R + 3, C - 1): "BL", (R + 3, C + 3): "BR"}
    for dr in range(3):
        sh[(R + dr, C - 1)], sh[(R + dr, C + 3)] = "L", "R"
    for dc in range(3):
        sh[(R + 3, C + dc)] = "B"
    for rc, nm in sh.items():
        out[rc] = ((JSH + SH_ORDER.index(nm)) | 0x80, SH_ORDER.index(nm))
    m = room["map"]
    for (r, c), (_, what) in out.items():     # the map agrees: machine and pole
        assert m[r][c] == ("B" if isinstance(what, int) else "x"), (r, c, what)   # solid, shield 'B'
    return out

# the cracked plates breaking (v64, Josh: a break-apart for Max's charge
# - Jake's dive too): three stages, the pieces thinning and dropping, then
# gone. On the screen only: they're open the moment they break.
CRUMBLE = 124
GLYPHS[CRUMBLE] = char(["2002", "0101", "2010", "0100", "2001", "1010", "0110", "1000"])
GLYPHS[CRUMBLE + 1] = char(["0000", "2000", "0001", "0100", "0000", "2010", "0001", "1100"])
GLYPHS[CRUMBLE + 2] = char(["0000", "0000", "0000", "0000", "0100", "0000", "1000", "0101"])
# live floor ('Z', Josh 2026-12-03: the gap only Ace's jet hop crosses):
# electrified - ice-blue arcs zigzagging over black, dark-blue sparks; its rows
# turn like the barrier's (Barrier), so the arcs crawl. Solid; standing on
# it fries a hero (Physics).
LIVE = 23
assert LIVE not in GLYPHS
GLYPHS[LIVE] = char(["2001", "0200", "0020", "1002", "0002", "0020", "0200", "2010"])
# Max's crate (Josh, 2026-12-03: the power push): 2 x 2 cells, drawn over
# the room (DrawCrate) - a riveted steel crate: a light rim (PF1), dark
# blue face (PF0) with an X brace in red-brown (PF2).
CRATE = 120
assert not set(range(CRATE, CRATE + 4)) & set(GLYPHS)
_CR = ["22222222",            # 8 px x 16 rows: two X-braced panels
       "21111112",
       "23111132",
       "21311312",
       "21133112",
       "21133112",
       "21311312",
       "23111132",
       "21111112",
       "23111132",
       "21311312",
       "21133112",
       "21133112",
       "21311312",
       "23111132",
       "22222222"]
for _k, (_r, _c) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):   # TL, TR, BL, BR
    GLYPHS[CRATE + _k] = char([row[_c * 4:_c * 4 + 4] for row in _CR[_r * 8:_r * 8 + 8]])
# Jake's shockwave (Josh, after v34: two pairs of parentheses running out
# both ways, electric blue - PF1, the ice blue): drawn as characters on the
# row just above the floor it runs on. "))" running right, "((" running
# left; it moves 2 px a frame, so each comes whole in one cell (on a cell's
# edge) or split across two (2 px in): 6 glyphs, WAVE_GLYPH + 0..5:
# right 0 whole, right 2 first cell, right 2 second; left the same.
WAVE_GLYPH = 40
_RP = ["20"] + ["02"] * 6 + ["20"]          # ")": 2 px wide
_LP = ["02"] + ["20"] * 6 + ["02"]          # "("
for _k, _p in enumerate((_RP, _LP)):
    GLYPHS[WAVE_GLYPH + 3 * _k] = char([a + a for a in _p])            # whole pair
    GLYPHS[WAVE_GLYPH + 3 * _k + 1] = char(["00" + a for a in _p])     # 2 px in: first cell
    GLYPHS[WAVE_GLYPH + 3 * _k + 2] = char([a + "00" for a in _p])     # ...second cell
assert not set(range(WAVE_GLYPH, WAVE_GLYPH + 6)) & set(BG_GLYPHS)
# combat rooms: the room's grey (PF3) is the laser color there, so their
# rock border uses ice instead of grey for its speckle (glyphs 20, 21)
GLYPHS[20] = char([r.replace("3", "2") for r in ROCK_A])
GLYPHS[21] = char([r.replace("3", "2") for r in ROCK_B])
INVERSE = 0x80
# The test hall's coarse enemies (v59): wall guns - light grey (PF2 is that
# grey in the test hall), set in the wall (solid); each fires a bolt along
# its floor every so often, its muzzle flashing (PF1, ice). Glyphs: gun
# firing right (on the left wall), left; the same flashing; the bolt.
GUN = 65
GLYPHS[GUN + 0] = char(["1100", "1300", "1333", "1333", "1300", "1100", "1100", "1100"])
GLYPHS[GUN + 1] = char(["0011", "0031", "3331", "3331", "0031", "0011", "0011", "0011"])
GLYPHS[GUN + 2] = char(["1100", "1302", "1332", "1332", "1302", "1100", "1100", "1100"])
GLYPHS[GUN + 3] = char(["0011", "2031", "2331", "2331", "2031", "0011", "0011", "0011"])
# the bolt (v60: laser yellow, PF3 - screen codes inverse; it glides 2 px a
# frame, Josh on the 800XL: 4 px every 2nd frame looked doubled): whole in a
# cell, or 2 px in - split over two cells (first, second)
GLYPHS[GUN + 4] = char(["0000", "0000", "0000", "3333", "3333", "0000", "0000", "0000"])
GLYPHS[GUN + 5] = char(["0000", "0000", "0000", "0033", "0033", "0000", "0000", "0000"])
GLYPHS[GUN + 6] = char(["0000", "0000", "0000", "3300", "3300", "0000", "0000", "0000"])
SOLID = {1: 1, 2: 1, 3: 1, LIVE: 1, 20: 1, 21: 1, 24: 1, 25: 1, INVERSE | 26: 1, INVERSE | 27: 1,
         GUN: 1, GUN + 1: 1, GUN + 2: 1, GUN + 3: 1}
# (v66) the jammer room's machine and pole: always solid; its shield's
# cells (JSH..JSH+7, inverse) are 'B' - air here, solid while the room is
# locked (Probe)
SOLID.update({JAM_V: 1, JAM_W: 1, JAM_Y | 0x80: 1, JPOLE: 1, JMOUNT: 1, JPX | 0x80: 1})
SOLID[SHUT] = 1                                    # (v68: a shut back door)
# everything else (background, the pipe) is air


def cell_code(i, r, c):
    """Screen code for cell (row r, col c) of room i: the look depends on
    the neighbours; the map symbol alone decides solidity (rooms.py)."""
    room = ROOMS[i]["map"]
    sym = room[r][c]
    for gr, gc, gd in ROOMS[i].get("guns", []):     # (the test hall's wall guns)
        if (gr, gc) == (r, c):
            assert sym == "#"
            return GUN if gd > 0 else GUN + 1
    jl = jam_layout(ROOMS[i])
    if (r, c) in jl:                                # (the jammer room's machine)
        return jl[(r, c)][0]
    if sym == ".":
        if any(ev["x"] // 4 <= c <= (ev["x"] + EV_W - 1) // 4 for ev in ROOMS[i]["elevators"]):
            return 0                                # a lift shaft: black
        return BG_CODE[i](r, c)
    if sym in "#x":
        border = r in (0, len(room) - 1) or c in (0, len(room[0]) - 1)
        if border:                                  # ice speckle (v57: in every room -
            return 20 + (r + c) % 2                 # PF3 is kept for energy: the shield)
        return 1 if sym == "#" else 3
    if sym == "B":
        return BARRIER
    if sym == "D":
        return SHUT
    if sym == "C":
        return CRACKED
    if sym == "Z":
        return LIVE
    if sym == "=":
        left = c == 0 or room[r][c - 1] != "="
        right = c == 39 or room[r][c + 1] != "="
        if left and not right:
            return 24
        if right and not left:
            return 25
        return 2
    raise ValueError(sym)

# Lift pipe: 8 px wide = two characters (left, right half). Drawn with the
# character's high bit set ("inverse"), which makes its '3' pixels use PF3,
# a metal grey of its own; '1' = PF0, the darker stone tone, is the shadow
# along the right edge (Josh: shading on one edge for depth).
# Glyph 4/5 = full height; glyphs 6.. = the pipe's top end inside a cell,
# k = 1..7 rows filled at the bottom of the cell (left, right pairs).
PIPE_L = "3333"
# right half: the shaded edge (its 2 right pixels) is a grey/black
# checkerboard, the nearest thing to tiny X's that fits 2 px (Josh chose
# option B after v9; v8 had grey/black lines)
PIPE_R = ["3303" if i % 2 == 0 else "3330" for i in range(8)]
PIPE_GLYPHS = {4: char([PIPE_L] * 8), 5: char(PIPE_R)}
for k in range(1, 8):
    PIPE_GLYPHS[6 + 2 * (k - 1)] = char(["0000"] * (8 - k) + [PIPE_L] * k)
    PIPE_GLYPHS[7 + 2 * (k - 1)] = char(["0000"] * (8 - k) + PIPE_R[8 - k:])
assert not set(PIPE_GLYPHS) & set(GLYPHS)
GLYPHS.update(PIPE_GLYPHS)
# screen codes for the pipe cell at fill k (0 = empty .. 8 = full), L and R
# (v61: not inverse - their grey is PF2, the room's machinery grey; PF3 is
# the laser yellow in every room, for shots and the shield)
PIPE_CODE_L = [0] + [(6 + 2 * (k - 1)) for k in range(1, 8)] + [4]
PIPE_CODE_R = [0] + [(7 + 2 * (k - 1)) for k in range(1, 8)] + [5]

# The lifts (v61, Josh: lifts as character graphics, off the sprites and
# off PF3): a slab 16 px wide (4 cells), 4 lines tall, its bottom corners
# off, in the machinery grey (PF2). Fixed glyphs for each line its top can
# be at in its cell (0-7): the 4 cells of that row - and for lines 5-7,
# where it reaches into the row below, that row's 4 too; its pipe (the
# middle two cells) below it in the same glyphs. Both lifts share them.
# (Fixed in the character set, so the VBI only writes screen codes - a
# first try filled 8 glyphs per lift each frame: the VBI grew too long.)
# Codes from LIFTG on, 44 of them: past the guns' and bolts' (65-71), through the
# waiting heroes' old slots (96-119, unused since v37).
LIFTG = 72
_SLAB = [["3333", "3333", "3333", "3333"]] * 3 + [["0333", "3333", "3333", "3330"]]
LIFT_CODE = []
_n = LIFTG
for _off in range(8):
    LIFT_CODE.append(_n)
    for _rr in range(2 if _off >= 5 else 1):
        for _c in range(4):
            rows = []
            for _ln in range(8):
                L = _rr * 8 + _ln - _off
                if 0 <= L <= 3:
                    rows.append(_SLAB[L][_c])
                elif L >= 4 and _c == 1:
                    rows.append(PIPE_L)
                elif L >= 4 and _c == 2:
                    rows.append(PIPE_R[_ln])
                else:
                    rows.append("0000")
            assert _n not in GLYPHS, _n
            GLYPHS[_n] = char(rows)
            _n += 1
assert _n <= 116 and _n - LIFTG == 44 and GUN + 6 < LIFTG
# ...and at the bottom, its top level with the floor's (176): the slab over
# the floor's top 4 lines, the grating's lower lines below (4 glyphs,
# LIFT_FLOOR). (Reaching 1-3 lines into the floor row as it starts up, it's
# drawn in the row above only, for those 3 frames.)
LIFT_FLOOR = _n
for _c in range(4):
    assert _n not in GLYPHS, _n
    GLYPHS[_n] = char([_SLAB[k][_c] for k in range(4)] + GRATE[4:])
    _n += 1
assert _n <= 120

# Palette (NTSC GTIA values): Dominion steel blue, ice, hot accent; grey
# for rock and the lift pipe. Kept darker than the lift ($0C) so it stays
# the brightest thing in its shaft.
# Jake: P0 orange suit ($2A, chosen by Josh in Altirra over $2C-$2E and
# $1A-$1E), P1 dark grey (suit panels, hair, gloves, soles), P2 skin.
COLORS = {"PF0": 0x94, "PF1": 0x9A, "PF2": 0x46, "BAK": 0x00,
          "PF3": 0x0A,                    # rock speckle, pipes, second lift: metal grey
          "P0": 0x2A, "P1": 0x04, "P2": 0x3C,
          "P3": 0x0A}                     # first elevator: the same grey as the second

# --------------------------------------------------------------------------
# Jake: 8 px wide, 20 px tall, three hardware players overlaid:
#   o = P0 (orange suit), g = P1 (dark grey), s = P2 (skin)
# Grey accents follow the cel art: chest ports, elbows, belly and hip
# panels, gloves, knees, boot soles. Drawn facing right; left is mirrored.
HEAD = ["...ggg..",
        "..ggggg.",
        "..gssss.",
        "..gssgs.",          # eye; no nose pixel past the face
        "...sss..",
        "..oggo.."]
FRAMES = {
    "idle": HEAD + ["oooooooo",
                    "o.oggo.o",          # chest ports
                    "o.oooo.o",
                    "g.oggo.g",          # gloves, belly port
                    "..oooo..",
                    "..oggo..",          # hip port
                    "..oo.oo.",
                    "..oo.oo.",
                    "..go.og.",          # knees
                    "..oo.oo.",
                    "..oo.oo.",
                    "..oo.oo.",
                    "..oo.oo.",
                    "..gg.ggg"],         # boot soles
    # the walk (v63, Josh: the old two poses - legs apart / legs together,
    # front-on - read as a crab walk). Now side-on like the aiming pose,
    # four poses of 4 frames: stride (near arm forward), passing (the back
    # leg swinging through, knee up), stride (near arm back), passing. The
    # strides are drawn a row lower: the body dips as the heel lands.
    "walk1": ["........"] + HEAD + ["..oooo..",
                                    "..ogoo..",
                                    "..ooooo.",
                                    "..oggog.",     # glove swung forward
                                    "..oooo..",
                                    "..oggo..",
                                    "..ooooo.",
                                    ".ooo.oo.",
                                    ".oo..go.",     # front knee
                                    "oo....oo",
                                    "oo.....o",
                                    "go.....o",
                                    "g.....gg"],    # back toe, front heel
    "walk2": HEAD + ["..oooo..",
                     "..ogoo..",
                     "..oooo..",
                     "..oggo..",
                     "..oogo..",                    # glove at the hip
                     "..ooooo.",
                     "..oo.oo.",
                     "..oo..oo",
                     "..go..go",                    # the swinging knee, up
                     "..oo.oo.",
                     "..oo.g..",
                     "..oo.g..",
                     "..oo....",
                     "..ggg..."],                   # the standing foot
    "walk3": ["........"] + HEAD + ["..oooo..",
                                    "..ogoo..",
                                    ".ooooo..",
                                    ".goggo..",     # glove swung back
                                    "..oooo..",
                                    "..oggo..",
                                    "..ooooo.",
                                    ".ooo.oo.",
                                    ".oo..go.",
                                    "oo....oo",
                                    "oo.....o",
                                    "go.....o",
                                    "g.....gg"],
    "jump": ["...ggg..",
             "..ggggg.",
             "g.gssss.",
             "o.gssgs.",
             "o..sss.o",
             "o.oggo.o",
             "oooooooo",
             "..oggo..",
             "..oooo..",
             "..oggo..",
             "..oooo..",
             ".ooooooo",
             ".go...og",
             "oo....oo",
             "oo...oo.",
             "gg...ggg",
             "........",
             "........",
             "........",
             "........"],
    # ducking: 12 px tall, in the bottom 12 rows (collision box py+8..py+19).
    # The head is the same 5 rows as standing (Josh: it mustn't shrink);
    # the body folds into 7 rows underneath: hunched shoulders, gloves on
    # the knees, folded thighs, bent legs.
    "duck": ["........"] * 8 + HEAD[:5] + ["oooooooo",
                                          "o.oggo.o",
                                          "g.oooo.g",
                                          "oooooooo",
                                          "go....og",
                                          "oo....oo",
                                          "gg....gg"],
    "crawl": ["........"] * 8 + HEAD[:5] + ["oooooooo",
                                           "o.oggo.o",
                                           "g.oooo.g",
                                           ".oooooo.",
                                           ".go..og.",
                                           ".oo..oo.",
                                           ".gg..gg."],
    # squash death (first pass, for Josh to judge): pressed flat in three
    # steps, eyes turn to x's, then gone; bottom-aligned on the floor
    "squash1": ["........"] * 10 + ["..ggggg.",
                                    ".gssssg.",
                                    ".gsgsgs.",
                                    "oooooooo",
                                    "o.oggo.o",
                                    "g.oooo.g",
                                    "oooooooo",
                                    "go....og",
                                    "oo....oo",
                                    "gg....gg"],
    "squash2": ["........"] * 14 + [".gggggg.",
                                    "gssgsgsg",
                                    "oooooooo",
                                    "ogooogoo",
                                    "oooooooo",
                                    "gggggggg"],
    # shooting (Josh, v19: from an extended arm, not the hip). Facing right;
    # the gun hand (glove 'g') is where the shot leaves: arm straight out at
    # row 7 (shot from px+8, py+7), raised above the head (shot from px+6,
    # py-4), or straight out while squatting (row 14: px+8, py+14)
    "shoot": HEAD + ["ooooooo.",
                     "o.oooggg",
                     "o.oooo..",
                     "g.oggo..",
                     "..oooo..",
                     "..oggo..",
                     "..oo.oo.",
                     "..oo.oo.",
                     "..go.og.",
                     "..oo.oo.",
                     "..oo.oo.",
                     "..oo.oo.",
                     "..oo.oo.",
                     "..gg.ggg"],
    "shootup": ["......gg",
                "...ggg.o",
                "..ggggoo",
                "..gssso.",
                "..gssgo.",
                "...sssoo",
                "..oggooo",
                "ooooooo.",
                "o.oggo..",
                "o.oooo..",
                "g.oggo..",
                "..oooo..",
                "..oo.oo.",
                "..oo.oo.",
                "..go.og.",
                "..oo.oo.",
                "..oo.oo.",
                "..oo.oo.",
                "..oo.oo.",
                "..gg.ggg"],
    "duckshoot": ["........"] * 8 + HEAD[:5] + ["ooooooo.",
                                               "o.oooggg",
                                               "g.oooo..",
                                               "oooooo..",
                                               "go....og",
                                               "oo....oo",
                                               "gg....gg"],
    "blank": ["........"] * 20,
}
# aiming (Josh, v20: the arm must really reach out, not tap the chest).
# 8 px can't hold a body and a straight arm, so these two are drawn 2 px
# further forward (Animate: doff): the body sits where it always does,
# turned side-on (back arm hidden), and the arm reaches 2 px past his
# usual outline. Fire held = arm out; the shot leaves the fist on release
# (px+10 / px-4). The old 'shoot' / 'duckshoot' frames are now the recoil.
_H2 = [r[2:] + ".." for r in HEAD]
FRAMES["aim"] = _H2 + ["oooo....",
                       "ooooooog",          # the arm, fist at the end (row 7)
                       "oooo...g",
                       "oggo....",
                       "oooo....",
                       "oggo...."] + [r[2:] + ".." for r in FRAMES["idle"][12:]]
# shooting diagonally up (Josh, after v29): fire held + stick pushed up-left
# or up-right. Drawn 2 px forward like the aiming frames; the fist is up
# by his face (shot from px+10 / px-4, py).
FRAMES["shootdiag"] = _H2[:2] + ["gssss..g",
                                 "gssgs.gg",          # the fist
                                 ".sss.oo.",
                                 "oggooo..",          # forearm, from the shoulder
                                 "ooooo...",
                                 "oooo....",
                                 "oooo....",
                                 "oggo....",
                                 "oooo....",
                                 "oggo...."] + [r[2:] + ".." for r in FRAMES["idle"][12:]]
# Jake's melee (Josh, 2026-12-02; after v34 only from a jump): dive - down
# + fire in the air: feet first, fists raised to hammer down; the strike
# as he lands - a punch into the floor (v72; was down on one knee, both
# fists down - Josh: it read as a squat).
FRAMES["slam2"] = [        # (v72, Josh: a punch into the ground, not a squat:
    "........",            #  crouched forward, the front fist driven straight
    "........",            #  down into the floor, the other cocked back)
    "........",
    "........",
    "........",
    "gg......",
    "go..ggg.",
    ".o.ggggg",
    ".oogssss",
    "..ogssgs",
    "..o.sss.",
    "..ooggoo",
    "..oooooo",
    "..oggo.o",
    ".ooooo.o",
    "oooooo.o",
    "oo..oo.o",
    "oo..oo.o",
    "go..oogg",
    "gg..gggg",
]
FRAMES["dive"] = [
    "g..ggg.g",
    "o.gggggo",
    "o.gsssso",
    "o.gssgso",
    "o..sss.o",
    "o.oggo.o",
    "oooooooo",
    "..oggo..",
    "..oooo..",
    "..oggo..",
    "..oooo..",
    "..oggo..",
    "..oooo..",
    "..oooo..",
    "..ogoo..",
    "..oooo..",
    "..oooo..",
    "..oooo..",
    "..gggg..",
    "..gggg..",
]
# Ace's melee (Josh, 2026-12-03): the jet hop kick - leaning back, one leg
# driven out straight ahead at hip height, the other tucked, a jet's
# exhaust (P1: his white) sputtering out behind the back boot.
FRAMES["kick"] = [         # (v45, Josh: the leg looked stubby - torso and head
    "........",            # moved back, leaning further, so the leg reaches
    "........",            # 4 px past him instead of 2: 8 px is the sprite's width)
    ".ggg....",
    "ggggg...",
    "gssss...",
    "gssgs...",
    ".sss....",
    "oggo....",
    "ooooo...",
    "goggo...",
    ".oooo...",
    ".oggo...",
    "oooooooo",
    "ooooooog",
    "oo......",
    "o.o.....",
    "go......",
    "g.g.....",
    ".g......",
    "g.g.....",
]
# Max's melee (Josh, 2026-12-03): the shoulder charge - head down, leaning
# hard into his lead shoulder, legs driving (also his push pose, shoving
# the crate).
FRAMES["charge"] = [
    "........",
    "........",
    "........",
    "....ggg.",
    "...ggggg",
    "...gssss",
    "..ogssgs",
    ".ooosss.",
    "ooooooog",
    "oooggooo",
    "ooooooo.",
    ".oogggo.",
    "..oooo..",
    "..ooooo.",
    ".oo..oo.",
    ".oo...oo",
    "oo....go",
    "go.....o",
    "g......o",
    "gg.....g",
]
# ...and his legs driving (v64, Josh: they froze while he pushed): the
# charge pose alternates with this one - the front knee driving up, the
# back leg shoving off its toe.
FRAMES["charge2"] = FRAMES["charge"][:12] + ["..oooo..",
                                             "..oooooo",
                                             "..oo..go",
                                             ".oo...oo",
                                             ".oo..oo.",
                                             "oo...oo.",
                                             "go...gg.",
                                             "gg......"]
FRAMES["duckaim"] = ["........"] * 8 + _H2[:5] + ["oooo....",
                                                 "ooooooog",   # arm (row 14)
                                                 "oggo...g",
                                                 "oooooo..",   # on one knee
                                                 "go..og..",
                                                 "oo..oo..",
                                                 "gg..ggg."]

# zapped by enemy fire (Josh, v19): the hero turns into a cloud of
# orange/yellow pixels that drifts upward and thins out (the rise is done
# by drawing him higher each frame). Built from his standing shape.
def _zap(keep, spread, seed):
    import random
    rng = random.Random(seed)
    src = [(r, c) for r, row in enumerate(FRAMES["idle"]) for c, ch in enumerate(row) if ch != "."]
    grid = [["."] * 8 for _ in range(20)]
    for r, c in src:
        if rng.random() < keep:
            r2 = max(0, min(19, r - rng.randint(0, spread)))
            c2 = max(0, min(7, c + rng.randint(-1, 1) * (spread > 0)))
            grid[r2][c2] = rng.choice("oog")       # yellow, yellow, orange
    return ["".join(row) for row in grid]
for _k, (_keep, _spread) in enumerate(((0.75, 1), (0.5, 3), (0.3, 5), (0.12, 6))):
    FRAMES[f"zap{_k + 1}"] = _zap(_keep, _spread, 40 + _k)

# fried on a live energy door (Josh, after v39/v41): the zap's very
# evaporation (zap1-4 above, rising), only in grey and white (DrawHero,
# Colors: COL_FRY0/1).

# Death, from the splat on (Josh, v7 feedback: "more visual weight... a
# small amount of blood... melt/dissolve into the ground"). In these frames
# P1 is blood: red, double width (8 bits = 16 px, centred on Jake), so the
# spatter and the pool can spread past his 8 px. Body rows use o/s only
# (P0/P2 cover the blood where they overlap). Both lists bottom-aligned.
E = "........"
DEATH = {
    "splat1": dict(body=[E] * 17 + ["sssosss.",
                                    "oooooooo",
                                    "o.oooo.o"],
                   blood=[E] * 12 + [".r....r.",
                                     E,
                                     "r..r..r.",
                                     ".....r..",
                                     ".r.....r",
                                     E,
                                     "r......r",
                                     "rr....rr"]),
    "splat2": dict(body=[E] * 17 + ["sssosss.",
                                    "oooooooo",
                                    "o.oooo.o"],
                   blood=[E] * 15 + ["......r.",
                                     ".r......",
                                     E,
                                     "r......r",
                                     "rrr..rrr"]),
    "melt1": dict(body=[E] * 18 + [".s.os.s.",
                                   "oo.oo.oo"],
                  blood=[E] * 18 + ["r......r",
                                    "rrrrrrrr"]),
    "melt2": dict(body=[E] * 19 + [".o..s.o."],
                  blood=[E] * 18 + [".r....r.",
                                    "rrrrrrrr"]),
    "melt3": dict(body=[E] * 19 + ["...o...."],
                  blood=[E] * 19 + ["rrrrrrrr"]),
    "pool": dict(body=[E] * 20,
                 blood=[E] * 19 + [".rrrrrr."]),
    "poolfade": dict(body=[E] * 20,
                     blood=[E] * 19 + ["..r.rr.."]),
}
ORDER = (["idle", "walk1", "walk2", "jump", "duck", "crawl", "squash1", "squash2"]
         + list(DEATH) + ["shoot", "shootup", "duckshoot", "zap1", "zap2", "zap3", "zap4", "blank", "aim", "duckaim", "shootdiag", "slam2", "dive", "kick", "charge", "walk3", "charge2"])
for k in ORDER:
    rows = DEATH[k]["body"] if k in DEATH else FRAMES[k]
    assert len(rows) == 20 and all(len(r) == 8 for r in rows), k
    if k in DEATH:
        b = DEATH[k]["blood"]
        assert len(b) == 20 and all(len(r) == 8 for r in b), k
        assert "g" not in "".join(rows), k
# which frame plays at each 4-frame beat of the death (dead_t >> 2)
DEATH_SEQ = (["squash1", "squash2"] + ["splat1"] * 2 + ["splat2"] * 3 + ["melt1"] * 3
             + ["melt2"] * 3 + ["melt3"] * 3 + ["pool"] * 3 + ["poolfade"] * 4)
# zapped: two beats of white flash (his standing shape), then the cloud
ZAP_SEQ = (["idle"] * 2 + ["zap1"] * 3 + ["zap2"] * 4 + ["zap3"] * 5 + ["zap4"] * 5
           + ["blank"] * 4)
assert len(ZAP_SEQ) == len(DEATH_SEQ)
BLOOD_FROM = 8          # dead_t from which P1 is the blood plane
COL_BLOOD = 0x44        # blood red ($42 read too dark on black)


def plane(rows, ch, mirror):
    out = []
    for r in rows:
        r = r[::-1] if mirror else r
        b = 0
        for c in r:
            b = (b << 1) | (1 if c == ch else 0)
        out.append(b)
    return out


lines = ["; generated by tools/citadel/make_assets.py - do not edit", ""]
for name, v in COLORS.items():
    lines.append(f"COL_{name} = ${v:02X}")
COL_LASER = 0x1E        # one color for every shot and bomb (Josh, v19)
COL_COARSE = 0x0C       # the coarse enemies' light grey (Josh, 2026-12-07)

# --- the three heroes -------------------------------------------------------
# In control: a full-color sprite (P0 suit, P1 accents/hair, P2 skin). For
# now Ace and Max use Jake's body in their own colors (their own art later).
HERO_COLORS = {"Jake": (0x2A, 0x04, 0x3C),   # gold-orange suit (Josh's pick), grey, skin
               "Ace": (0x88, 0x0E, 0x3C),    # blue suit, white trim and hair
               "Max": (0xC6, 0x02, 0x3C)}    # green suit, black hair and trim
# Waiting: drawn into the room in its own two cool tones (1 = steel blue,
# 2 = ice), so they read as "on standby"; each hero maps his suit / accents
# / skin differently so the three can be told apart.
STANDBY_TONES = {"Jake": {"o": 2, "g": 1, "s": 1},
                 "Ace": {"o": 1, "g": 2, "s": 2},
                 "Max": {"o": 1, "g": 1, "s": 2}}
lines.append("; heroes: colors in control (P0, P1, P2), in switching order")
for k, n in enumerate(("hero_c0", "hero_c1", "hero_c2")):
    lines.append(f"{n}: .byte " + ",".join(f"${HERO_COLORS[h][k]:02X}" for h, _ in HEROES))
lines.append("; where each hero starts: room, x, y (v55: each in his own room)")
lines.append("hero_r0: .byte " + ",".join(str(r) for r, _, _ in START))
lines.append("hero_x0: .byte " + ",".join(str(x) for _, x, _ in START))
lines.append("hero_y0: .byte " + ",".join(str(y) for _, _, y in START))
lines.append(f"ARRIVE_Y = {ARRIVE_Y}")
lines.append("; arriving through a door: px of the leader, next, last - at the")
lines.append("; next room's left edge, then at its right edge")
lines.append("arrive: .byte " + ",".join(str(v) for v in ARRIVE["left"] + ARRIVE["right"]))
lines.append("; standby images (waiting heroes): per hero, facing and pixel offset")
lines.append("; in the cell (0-3), 20 rows of 3 values + 3 masks (one byte per cell,")
lines.append("; 4 px x 2 bits)")
lines.append('.segment "STANDBY"    ; (v70: copied to RAM at power-on - the waiting heroes')
lines.append("                      ; are drawn again, in the rooms all three share)")
_sb = []
for h, _ in HEROES:
    for mirror in (False, True):
        for shift in range(4):
            name = f"sb_{h.lower()}_{'l' if mirror else 'r'}{shift}"
            _sb.append(name)
            rows = []
            for r in FRAMES["idle"]:
                r = r[::-1] if mirror else r
                v = m = 0
                for ch in r:
                    t = STANDBY_TONES[h].get(ch, 0)
                    v = (v << 2) | t
                    m = (m << 2) | (3 if t else 0)
                v <<= 8 - 2 * shift              # 8 px into 12, shifted right
                m <<= 8 - 2 * shift
                rows += [v >> 16, (v >> 8) & 0xFF, v & 0xFF, m >> 16, (m >> 8) & 0xFF, m & 0xFF]
            lines.append(f"{name}: .byte " + ",".join(f"${b:02X}" for b in rows))
lines.append('.segment "RODATA"')
lines.append("sb_lo: .byte " + ",".join(f"<{n}" for n in _sb))
lines.append("sb_hi: .byte " + ",".join(f">{n}" for n in _sb))
lines.append(f"NROOMS = {len(ROOMS)}")
assert len(ROOMS) <= 16                     # rsolved etc. have 16 slots (v70)
lines.append(f"BARRIER = {BARRIER}")
lines.append(f"CRACKED = {CRACKED}")
lines.append(f"CRUMBLE = {CRUMBLE}   ; its three breaking stages: CRUMBLE..CRUMBLE+2")
lines.append(f"LIVE = {LIVE}")
lines.append(f"CRATE = {CRATE}   ; Max's crate: glyphs CRATE..CRATE+3 (TL, TR, BL, BR)")
lines.append(f"WAVE_GLYPH = {WAVE_GLYPH}")
# the Doom drone (player 3, 8 x 8): a hovering eye-pod with stub wings,
# two frames (rotor blur), and two explosion frames
DRONE_FRAMES = {
    "fly1": ["..XXXX..",
             ".XXXXXX.",
             "XX.XX.XX",
             "XXXXXXXX",
             "X.XXXX.X",
             "..XXXX..",
             ".X....X.",
             "X......X"],
    "fly2": ["..XXXX..",
             ".XXXXXX.",
             "XX.XX.XX",
             "XXXXXXXX",
             ".XXXXXX.",
             "..XXXX..",
             "..X..X..",
             ".X....X."],
    "boom1": ["...X....",
              ".X.X.X..",
              "..XXX...",
              "XXX.XXX.",
              "..XXX...",
              ".X.X.X..",
              "...X..X.",
              "X......."],
    "boom2": ["X..X..X.",
              "........",
              ".X...X..",
              "...X...X",
              "X.......",
              "..X..X..",
              "........",
              "X..X...X"],
}
lines.append("; the drone: fly1, fly2, boom1, boom2 (8 rows each)")
lines.append("drone_gfx:")
for k in ("fly1", "fly2", "boom1", "boom2"):
    rows = DRONE_FRAMES[k]
    assert len(rows) == 8 and all(len(r) == 8 for r in rows), k
    lines.append("  .byte " + ",".join(f"${int(r.replace('X', '1').replace('.', '0'), 2):02X}" for r in rows))
lines.append("COL_DRONE = $34      ; rust red")
# the sentry robot (player 3, 8 x 16): a squat armoured walker - a domed
# head with one eye slit, a heavy shield-plate body, piston legs; two
# walking frames (legs), and the drone's two explosion frames (scaled 2x up)
SENTRY_FRAMES = {
    "walk1": ["..XXXX..",
              ".XXXXXX.",
              ".X....X.",
              ".XXXXXX.",
              "XXXXXXXX",
              "X.XXXX.X",
              "XXXXXXXX",
              "X.XXXX.X",
              "XXXXXXXX",
              ".XXXXXX.",
              "..X..X..",
              "..X..X..",
              ".XX..XX.",
              ".X....X.",
              ".X....X.",
              "XX....XX"],
    "walk2": ["..XXXX..",
              ".XXXXXX.",
              ".X....X.",
              ".XXXXXX.",
              "XXXXXXXX",
              "X.XXXX.X",
              "XXXXXXXX",
              "X.XXXX.X",
              "XXXXXXXX",
              ".XXXXXX.",
              "..X..X..",
              "..X..X..",
              "..XXXX..",
              "..X..X..",
              ".XX..XX.",
              ".X....X."],
}
for k in ("boom1", "boom2"):
    SENTRY_FRAMES[k] = [r for r in DRONE_FRAMES[k] for _ in (0, 1)]
lines.append("; the sentry: walk1, walk2, boom1, boom2 (16 rows each)")
lines.append("sentry_gfx:")
for k in ("walk1", "walk2", "boom1", "boom2"):
    rows = SENTRY_FRAMES[k]
    assert len(rows) == 16 and all(len(r) == 8 for r in rows), k
    lines.append("  .byte " + ",".join(f"${int(r.replace('X', '1').replace('.', '0'), 2):02X}" for r in rows))
lines.append("COL_SENTRY = $16     ; dull brass")
lines.append(f"COL_LASER = ${COL_LASER:02X}      ; every shot and bomb (combat rooms: PF3, the missiles' color)")
lines.append("COL_BOOM = $2C       ; orange-yellow")
lines.append(f"START_ROOM = {START_ROOM}")
lines.append(f"SPAWN_X = {START_SPAWN[0]}")
lines.append(f"SPAWN_Y = {START_SPAWN[1]}")
lines.append(f"LIFTG = {LIFTG}   ; the lifts' glyphs")
lines.append(f"LIFT_FLOOR = {LIFT_FLOOR}   ; ...a lift at the bottom, level with the floor")
lines.append('.segment "RAMCODE"')
lines.append("lift_code: .byte " + ",".join(str(c) for c in LIFT_CODE) + "   ; by its top's line in its cell")
lines.append('.segment "RODATA"')
lines.append("pipe_code_l:")
lines.append("  .byte " + ",".join(f"${c:02X}" for c in PIPE_CODE_L))
lines.append("pipe_code_r:")
lines.append("  .byte " + ",".join(f"${c:02X}" for c in PIPE_CODE_R))
lines.append("")
lines.append("; per room (index = room number): its lifts (1 or 2: lift 0 at")
lines.append("; [room], lift 1 at [NROOMS + room]), pipe columns, neighbours")
cols = {"rm_nl": [], "rm_left": [], "rm_right": [], "rm_drone": [], "rm_wp0": [], "rm_nwp": [],
        "rm_crackn": [], "rm_bcol": [], "rm_brow": [],
        "rm_sentry": [], "rm_sn_x1": [], "rm_sn_x2": [], "rm_sn_y": [], "rm_cracks": [],
        "rm_sn_p0": [], "rm_sn_pn": []}
sn_px, sn_pw = [], []
wp_x, wp_y = [], []
for i, room in enumerate(ROOMS):
    cols["rm_nl"].append(len(room["elevators"]))
    cols["rm_left"].append(room["exits"].get("left", 0xFF))
    cols["rm_right"].append(room["exits"].get("right", 0xFF))
    d = room.get("drone")
    cols["rm_drone"].append(1 if d else 0)
    sn = room.get("sentry")
    cols["rm_sentry"].append(1 if sn else 0)
    cols["rm_sn_x1"].append(sn["x1"] if sn else 0)
    cols["rm_sn_x2"].append(sn["x2"] if sn else 0)
    cols["rm_sn_y"].append(sn["y"] if sn else 0)
    cols["rm_sn_p0"].append(len(sn_px))          # its patrol: legs in sn_px / sn_pw
    cols["rm_sn_pn"].append(len(sn["path"]) if sn else 1)
    for x, w in (sn["path"] if sn else [(0, 0)]):
        sn_px.append(x)
        sn_pw.append(w)
    crow = sorted({r for r, row in enumerate(room["map"]) if "C" in row})
    assert crow == list(range(crow[0], crow[0] + len(crow))) if crow else True, room["name"]
    cols["rm_cracks"].append(crow[0] if crow else 0)         # (OpenCracks: first row...
    cols["rm_crackn"].append(len(crow))                      # ...and how many, v48)
    cr = room.get("crate")
    cols["rm_bcol"].append(cr["col"] if cr else 0xFF)        # Max's crate: its left column
    cols["rm_brow"].append(cr["row"] if cr else 0xFF)        # ...and top row ($FF: none)
    cols["rm_wp0"].append(len(wp_x))
    cols["rm_nwp"].append(len(d["path"]) if d else 1)
    for x, y in (d["path"] if d else [(0, 0)]):
        assert not d or (0 <= x <= 151 and 8 <= y <= 168), (room["name"], x, y)
        wp_x.append(x)
        wp_y.append(y)
lcols = {"rm_ev_x": [], "rm_ev_top": [], "rm_ev_bot": [], "rm_ev_wb": [], "rm_ev_wt": [],
         "rm_pipe": []}
for k in range(2):
    for i, room in enumerate(ROOMS):
        evs = room["elevators"]
        ev = evs[k] if k < len(evs) else dict(x=0, top=0, bottom=0, wait_bottom=1, wait_top=1)
        pipe = (ev["x"] + 4) // 4
        if k < len(evs):
            for r in range(1, FLOOR_ROW):    # the pipe's cells must be open air
                assert room["map"][r][pipe] == "." and room["map"][r][pipe + 1] == ".", (room["name"], k, r)
        for key, v in (("rm_ev_x", ev["x"]), ("rm_ev_top", ev["top"]), ("rm_ev_bot", ev["bottom"]),
                       ("rm_ev_wb", ev["wait_bottom"]), ("rm_ev_wt", ev["wait_top"]),
                       ("rm_pipe", pipe)):
            lcols[key].append(v)
cols["wp_x"], cols["wp_y"] = wp_x, wp_y
cols["sn_px"], cols["sn_pw"] = sn_px, sn_pw
# PF3: the laser yellow in every room (v61: the pipes, lifts and rock are
# off PF3 - shots and the shield are its only users)
cols["rm_pf3"] = [COL_LASER for room in ROOMS]
# PF2: the hot accent (the walkways' end lights, the barrier, the crate's
# brace); in a room with lifts or rock, the machinery grey (v61) - its end
# lights grey too; in the test hall the coarse enemies' light grey (v59)
cols["rm_pf2"] = [COL_COARSE if room.get("guns") or room.get("jammer") else
                  COLORS["PF3"] if room["elevators"] or room["background"] == "rock" else COLORS["PF2"]
                  for room in ROOMS]
# (v65) the halls - the test hall's guns and player-3 bands; the jammer
# rooms - the heroes' guns jammed, a machine, the sparks
cols["rm_hall"] = [1 if room.get("guns") else 0 for room in ROOMS]
# (v68) the way through: each room's challenge (0 none, 1 drone, 2 sentry,
# 3 crate, 4 jammer: done flag rdone), its shut back door (column; $FF
# none) - first row, rows - and where its crate is in place
cols["rm_chal"] = [CHALLENGES.index(r["challenge"]) + 1 if r["challenge"] else 0 for r in ROOMS]
cols["rm_bdc"] = [(0 if r["back"] == "left" else 39) if r["back"] else 255 for r in ROOMS]
cols["rm_bdr"] = [min(door_rows(r, r["back"])) if r["back"] else 0 for r in ROOMS]
cols["rm_bdn"] = [len(door_rows(r, r["back"])) if r["back"] else 0 for r in ROOMS]
cols["rm_bsol"] = [r["crate"]["solved"] if r.get("crate") else 0 for r in ROOMS]
cols["rm_jam"] = [1 if room.get("jammer") else 0 for room in ROOMS]
# (v70) the rooms all three share (outside the hub, the hub): the waiting
# two drawn in, no shields or timers, all three through a door together
cols["rm_tog"] = [1 if room.get("together") else 0 for room in ROOMS]
for k, vals in list(cols.items()) + list(lcols.items()):
    lines.append(f"{k}: .byte " + ",".join(str(v) for v in vals))
# (v67) the rooms' maps live in more than one bank: the path's rooms in
# bank 0 (8 fill it), then banks 6, 7, ...; the test rooms (no doors) in
# bank 5. On entering a room its map is copied to RAM (MAPRAM), which is
# what play reads.
ROOM_BANKS = []
_n_path = 0
for _r in ROOMS:
    if not _r["exits"] or _r.get("test"):       # (v70: and the test rooms with doors)
        ROOM_BANKS.append(5)
    else:
        ROOM_BANKS.append(0 if _n_path < 8 else 6 + (_n_path - 8) // 8)
        _n_path += 1
assert max(ROOM_BANKS) <= 14
lines.append("room_lo: .byte " + ",".join(f"<room_map{i}" for i in range(len(ROOMS))))
lines.append("room_hi: .byte " + ",".join(f">room_map{i}" for i in range(len(ROOMS))))
lines.append("room_bank: .byte " + ",".join(str(b) for b in ROOM_BANKS) + "   ; (v67) which bank its map is in")
lines.append("")
lines.append('.segment "BANK6"')               # (declared: room for more rooms)
for i, room in enumerate(ROOMS):
    lines.append(f'.segment "BANK{ROOM_BANKS[i]}"')
    lines.append(f"; room {i} ({room['name']}), 40 x 24 character codes")
    lines.append(f"room_map{i}:")
    for r in range(len(room["map"])):
        codes = [cell_code(i, r, c) for c in range(40)]
        for c, code in enumerate(codes):    # the look never changes solidity
            if code not in (BARRIER, CRACKED, LIVE):
                assert SOLID.get(code, 0) == (room["map"][r][c] in SOLID_CELLS), (i, r, c)
        lines.append("  .byte " + ",".join(f"${code:02X}" for code in codes))
lines.append('.segment "RODATA"')
lines.append("")
lines.append("; solidity by screen code (0..255; codes with the high bit set, like")
lines.append("; the pipe, are scenery)")
lines.append("solid_tab:")
for i in range(0, 256, 32):
    lines.append("  .byte " + ",".join(str(SOLID.get(j, 0)) for j in range(i, i + 32)))
lines.append("")
lines.append(f"NFRAMES = {len(ORDER)}   ; frames per facing")
lines.append(f"COL_BLOOD = ${COL_BLOOD:02X}")
lines.append(f"BLOOD_FROM = {BLOOD_FROM}   ; dead_t from which P1 is blood (red, double width)")
lines.append(f"DEATH_BEATS = {len(DEATH_SEQ)}")
lines.append("; frame for each 4-frame beat of the death sequence (dead_t >> 2)")
lines.append("death_seq:")
lines.append("  .byte " + ",".join(str(ORDER.index(k)) for k in DEATH_SEQ))
lines.append("zap_seq:")
lines.append("  .byte " + ",".join(str(ORDER.index(k)) for k in ZAP_SEQ))
lines.append("COL_FRY0 = $08      ; fried: the zap's cloud in medium grey (P0, P2)...")
lines.append("COL_FRY1 = $0E      ; ...and white (P1)")
for k in ("shoot", "shootup", "duckshoot", "blank", "aim", "duckaim", "shootdiag",
          "slam2", "dive", "kick", "charge", "walk1", "walk2", "walk3", "charge2"):
    lines.append(f"FR_{k.upper()} = {ORDER.index(k)}")
# the walk's four poses (v63), 4 frames each: stride, pass, stride, pass
lines.append("walk_seq: .byte " + ",".join(str(ORDER.index(k)) for k in ("walk1", "walk2", "walk3", "walk2")))
lines.append("COL_ZAP0 = $1E      ; zap cloud: yellow")
lines.append("COL_ZAP1 = $2C      ; orange")
lines.append("; Jake frames: " + ", ".join(ORDER) + "; right-facing then left-facing,")
lines.append("; each 60 bytes = P0 (20 rows), P1 (20 rows), P2 (20 rows)")
lines.append("; (in the death frames from splat1 on, P1 is the blood plane)")
lines.append(f"FRAMES_LEN = {len(ORDER) * 2 * 60}")
lines.append('.segment "BANK1"      ; (copied to RAM at power-on: FRAMERAM)')
lines.append("jake_frames:")
for mirror in (False, True):
    for k in ORDER:
        if k in DEATH:
            planes = (plane(DEATH[k]["body"], "o", mirror), plane(DEATH[k]["blood"], "r", mirror),
                      plane(DEATH[k]["body"], "s", mirror))
        else:
            planes = tuple(plane(FRAMES[k], ch, mirror) for ch in "ogs")
        for p in planes:
            lines.append("  .byte " + ",".join(f"${b:02X}" for b in p))
lines.append("; (v66) the jammer room's own characters, codes JSH on (power-on: into its")
lines.append("; copy of the character set, CHARRAM2)")
lines.append("jam_chars:")
for _c in sorted(JAM_OVL):
    lines.append("  .byte " + ",".join(f"${b:02X}" for b in JAM_OVL[_c]))
lines.append(f"JAM_CHARS_N = {len(JAM_OVL)}")
lines.append('.segment "RODATA"')
lines.append("; sound effects (tools/citadel/sfx.py): per frame AUDC, AUDF; AUDC 0 ends")
for i, (name, (ch, frames)) in enumerate(EFFECTS.items()):
    lines.append(f"SFX_{name.upper()} = {i + 1}   ; channel {ch}")
    lines.append(f"SFXCH_{name.upper()} = {ch - 1}")
_th = [i for i, r in enumerate(ROOMS) if r.get("bands")]
_jh = [i for i, r in enumerate(ROOMS) if r.get("jammer")]
assert len(_jh) == 1 and not ROOMS[_jh[0]]["elevators"]   # (its characters are the lifts')
_JH = ROOMS[_jh[0]]
assert len(_th) == 1
_TH = ROOMS[_th[0]]
lines.append('.segment "RAMCODE"    ; (v59) the test hall: its wall guns, its bands of player 3')
lines.append(f"TEST_HALL = {_th[0]}")
lines.append(f"GUN = {GUN}   ; wall gun glyphs: firing right, left; flashing right, left; the bolt")
lines.append(f"NGUNS = {len(_TH['guns'])}")
lines.append("gun_row: .byte " + ",".join(str(g[0]) for g in _TH["guns"]))
lines.append("gun_col: .byte " + ",".join(str(g[1]) for g in _TH["guns"]))
lines.append("gun_dir: .byte " + ",".join(str(g[2] & 0xFF) for g in _TH["guns"]))
# bands: band k > 0 starts at a row boundary; its DLI is on the row before
_bands = _TH["bands"]
assert _bands[0][0] == 0 and all(b[0] % 8 == 0 for b in _bands) and len(_bands) == 3
lines.append("band_dlrow: .byte " + ",".join(str(b[0] // 8 - 1) for b in _bands[1:]) + "   ; rows with a DLI")
lines.append("band_col: .byte " + ",".join(f"${b[1]:02X}" for b in _bands))
VOFF = 24                                          # (v70) player memory row of playfield line 0
lines.append(f"DLV = {(_bands[1][0] + _bands[2][0]) // 4 + VOFF // 2}   ; (VCOUNT between the two band DLIs)")
_ens = [(k, e) for k, b in enumerate(_bands) for e in b[2]]
_SHAPES = {
    "skimmer": [[0b00111100, 0b01111110, 0b11011011, 0b11111111, 0b01111110, 0b00100100, 0b01000010, 0b00000000],
                [0b00111100, 0b01111110, 0b11011011, 0b11111111, 0b01111110, 0b01000010, 0b00100100, 0b00000000]],
    "crawler": [[0b00011000, 0b00111100, 0b01111110, 0b11011011, 0b11111111, 0b10100101, 0b10100101, 0b01000010],
                [0b00011000, 0b00111100, 0b01111110, 0b11011011, 0b11111111, 0b01011010, 0b01011010, 0b10000001]],
}
for _b, _e in _ens:
    assert _bands[_b][0] + 2 <= _e[1] and _e[1] + 8 <= (_bands[_b + 1][0] - 2 if _b < 2 else 192), _e
    # (Josh, 2026-12-10) a patrolling enemy stops at steps and walls: its
    # whole route clear of the room's solid cells
    for _y in range(_e[1], _e[1] + 8):
        for _x in range(_e[2], _e[3] + 8):
            assert _TH["map"][_y // 8][_x // 4] == ".", (_e, _x, _y)
lines.append(f"NEN = {len(_ens)}")
lines.append("en_band: .byte " + ",".join(str(b) for b, _ in _ens))
lines.append("en_two: .byte " + ",".join(str(int(len(_bands[b][2]) == 2)) for b, _ in _ens) + "   ; (its band has two: by turns)")
lines.append("en_sub: .byte " + ",".join(str(_bands[b][2].index(e)) for b, e in _ens) + "   ; (which of them)")
lines.append("en_y: .byte " + ",".join(str(e[1]) for _, e in _ens))
lines.append("en_x0: .byte " + ",".join(str(e[2]) for _, e in _ens))
lines.append("en_x1: .byte " + ",".join(str(e[3]) for _, e in _ens))
lines.append("en_shp: .byte " + ",".join(str(list(_SHAPES).index(e[0]) * 16) for _, e in _ens) + "   ; (offset in en_img)")
lines.append("en_img: .byte " + ",".join(str(v) for nm in _SHAPES for fr in _SHAPES[nm] for v in fr))
# the test hall's layout, and the game's start (T toggles between them)
_sp = _TH["spawn"]
_tl = [(_th[0], _sp[0], _sp[1]), (_th[0], _sp[0] + 24, _sp[1]), (_th[0], _sp[0] + 48, _sp[1])]
lines.append("th_lay: .byte " + ",".join(str(v) for v in [r for r, _, _ in _tl] + [x for _, x, _ in _tl] + [y for _, _, y in _tl]))
_jl = [(_jh[0], _JH["spawn"][0] + 24 * k, _JH["spawn"][1]) for k in range(3)]
lines.append("jh_lay: .byte " + ",".join(str(v) for v in [r for r, _, _ in _jl] + [x for _, x, _ in _jl] + [y for _, _, y in _jl]))
lines.append(f"JAM_HALL = {_jh[0]}")
# (v70) outside the hub, as H puts the heroes there (and H again: back)
from rooms import HUB_START, OUTSIDE_HUB, HUB, TOG_GAP
lines.append('.segment "BANK0"      ; (v70: read only in play)')
lines.append("hb_lay: .byte " + ",".join(str(v) for v in [r for r, _, _ in HUB_START] + [x for _, x, _ in HUB_START]
                                          + [y for _, _, y in HUB_START]))
lines.append('.segment "RAMCODE"')
lines.append(f"OUTSIDE_HUB = {OUTSIDE_HUB}")
lines.append(f"HUB = {HUB}")
lines.append(f"TOG_GAP = {TOG_GAP}")
lines.append(f"TGLYPH = {LIFTG}   ; (v70) the waiting heroes' glyphs in a together room's character set (the lifts' codes)")
assert LIFTG + 24 <= 116
lines.append(f"SHUT = {SHUT}   ; (v68) a shut back door's character")
lines.append(f"JAM_Y = {JAM_Y}   ; the jammer's light glyphs: yellow, white-grey")
lines.append(f"JAM_W = {JAM_W}")
lines.append("jam_on: .byte " + ",".join(f"${b:02X}" for b in char(JAM_LIT)) + "   ; a light lit...")
lines.append("jam_off: .byte " + ",".join(f"${b:02X}" for b in char(JAM_OFF)) + "   ; ...and dark")
# the machine (v66): its box, where its charges start, its shield's cells
_jm = _JH["jammer"]
lines.append(f"JM_X0 = {_jm['col'] * 4}   ; the machine's box (shots hit it)")
lines.append(f"JM_X1 = {_jm['col'] * 4 + 11}")
lines.append(f"JM_Y0 = {_jm['row'] * 8}")
lines.append(f"JM_Y1 = {_jm['row'] * 8 + 23}")
lines.append(f"JM_FX = {_jm['col'] * 4 + 5}   ; a charge starts here (under the shield's bottom)")
lines.append(f"JM_FY = {(_jm['row'] + 4) * 8}")
lines.append(f"JM_HP = {JM_HP}")
lines.append(f"CHG_V = {CHG_V}")
lines.append(f"CHG_CD = {CHG_CD}")
lines.append(f"JSH = {JSH}   ; the shield's characters: JSH + 8 * stage + shape (inverse)")
lines.append(f"JPX = {JPX}   ; the pole through it: JPX + stage")
lines.append(f"JPOLE = {JPOLE}")
_cells = sorted((rc, w) for rc, (_, w) in jam_layout(_JH).items() if w not in ("m", "p"))
lines.append(f"JSH_N = {len(_cells)}")
lines.append("jsh_r: .byte " + ",".join(str(r) for (r, _), _ in _cells) + "   ; the shield's cells: row...")
lines.append("jsh_c: .byte " + ",".join(str(c) for (_, c), _ in _cells) + "   ; ...column...")
lines.append("jsh_k: .byte " + ",".join(str(8 if w == "x" else w) for _, w in _cells) + "   ; ...shape (8: the pole)")
lines.append('.segment "RAMCODE"    ; (v57) the shield outline: missile bits per march phase and line')
lines.append(f"SH_H = {SH_H}   ; the outline's lines")
lines.append("sh_mtab: .byte " + ",".join(f"${b:02X}" for b in SH_MTAB))
lines.append('.segment "SFXDATA"    ; (v50: kept in bank 3, copied to RAM at power-on -')
lines.append("                      ; banks 0 and 15 are full; the VBI plays them from RAM)")
for name, (ch, frames) in EFFECTS.items():
    lines.append(f"sfx_{name}: .byte " + ",".join(f"${c:02X},${f:02X}" for c, f in frames) + ",0")
lines.append('.segment "RODATA"')
lines.append(f"HUM_C = ${LIFT_HUM['dist'] | LIFT_HUM['vol']:02X}   ; the lifts' hum (sfx.py LIFT_HUM)")
lines.append(f"HUM_PERIOD = {LIFT_HUM['period']}")
lines.append("; a live drone's hum (sfx.py DRONE_HUM): AUDC per frame (x4), AUDF per 8 frames (x2)")
lines.append("dhum_v: .byte " + ",".join(f"${DRONE_HUM['dist'] | v:02X}" for v in DRONE_HUM["vol"]))
lines.append("dhum_f: .byte " + ",".join(str(f) for f in DRONE_HUM["audf"]))
lines.append(f"SW_C = ${SENTRY_WHINE['dist'] | SENTRY_WHINE['vol']:02X}   ; the sentry's whine (sfx.py SENTRY_WHINE)")
lines.append("swhine_f: .byte " + ",".join(str(f) for f in SENTRY_WHINE["audf"]))
lines.append("; per lift: rising pair, sinking pair")
lines.append("hum_f: .byte " + ",".join(str(v) for lf in LIFT_HUM["lifts"] for v in lf["up"] + lf["down"]))
lines.append(".export " + ", ".join(f"sfx_{n}" for n in EFFECTS))
lines.append("sfx_lo: .byte " + ",".join(f"<sfx_{n}" for n in EFFECTS))
lines.append("sfx_hi: .byte " + ",".join(f">sfx_{n}" for n in EFFECTS))
# the status line (v50; Josh: at the bottom; v51 layout, Josh after v50):
# mode 2 text in the OS's own font, copied to RAM (FONTRAM) so two icons
# can be added - an hourglass and a shield; the heart in place of the
# font's own (ATASCII 0; v63). 40 characters, ANTIC codes (ATASCII 32-95 -> 0-63; the
# graphics characters ATASCII 0-31 -> 64-95). The icons take their colour
# from a sprite under each (a hi-res pixel takes the hue of what's beneath
# it): hearts red (players 0-2), the clock flashing red in its last
# minute (player 3, quad width). Everything else the bar's blues (Josh,
# after v51: no yellow shields - the shield light blue, with a cross).
# Placeholders: 15:00, 5 lives and 3 shields each.
ICON = {"H": 0x41, "S": 0x42, "L": 0x40}       # hourglass, shield, heart (ANTIC codes)
STATUS_TEXT = "H15:00  JAKE L5 S3  ACE L5 S3  MAX L5 S3"
assert len(STATUS_TEXT) == 40
def _code(ch):
    return ICON[ch] if ch in ICON else ord(ch) - 32
lines.append(".segment \"BANK0\"      ; (read only with bank 0 in - st_hpos stays fixed: PlayOof)")
lines.append("status_tmpl: .byte " + ",".join(str(_code(ch)) for ch in STATUS_TEXT))
lines.append("TIME_MIN = 15          ; the countdown starts here (placeholder, game time)")
lines.append("FLASH_SECS = 60        ; ...and flashes red from here on (Josh, after v50)")
lines.append(f"ST_MIN = {STATUS_TEXT.index('15')}")
lines.append(f"ST_SEC = {STATUS_TEXT.index(':') + 1}")
lines.append(f"ST_ZERO = {ord('0') - 32}")
_nm = [(STATUS_TEXT.index(n), STATUS_TEXT.index(n) + len(n)) for n in ("JAKE", "ACE", "MAX")]
lines.append("st_nm0: .byte " + ",".join(str(a) for a, _ in _nm) + "   ; the names: first...")
lines.append("st_nm1: .byte " + ",".join(str(b) for _, b in _nm) + "   ; ...and one past the last")
_hearts = [k for k, ch in enumerate(STATUS_TEXT) if ch == "L"]
_shields = [k for k, ch in enumerate(STATUS_TEXT) if ch == "S"]
assert len(_hearts) == len(_shields) == 3 and STATUS_TEXT[0] == "H"
lines.append("st_lv: .byte " + ",".join(str(k + 1) for k in _hearts) + "   ; each hero's lives digit")
lines.append("st_sh: .byte " + ",".join(str(k + 1) for k in _shields) + "   ; ...and shields digit")
# the icons: 8 x 8 hi-res (2 per colour clock)
_HOURGLASS = [0x7E, 0x3C, 0x3C, 0x18, 0x18, 0x24, 0x5A, 0x7E]
_SHIELD = [0x7E, 0x66, 0x42, 0x66, 0x66, 0x24, 0x18, 0x00]   # a cross on it (v52)
# the heart (v63, Josh on the 800XL: a black box behind the hearts). The
# OS font's heart has half-lit colour clocks (0x36, 0x7F...); under its
# red sprite the unlit half takes the sprite's own colour ($40, near
# black). Drawn now in whole colour clocks (pairs of hi-res pixels), so
# every clock the sprite covers is lit and the rest stays the bar's blue.
_HEART = [0x00, 0x33, 0x3F, 0x3F, 0x3F, 0x0C, 0x00, 0x00]
assert all(((r >> s) & 3) in (0, 3) for r in _HEART for s in (0, 2, 4, 6))
lines.append("icon_glyphs: .byte " + ",".join(f"${b:02X}" for b in _HEART + _HOURGLASS + _SHIELD)
             + "   ; heart, hourglass, shield -> FONTRAM codes $40, $41, $42 (v66: the jam")
lines.append("                      ; icon gone - Josh: it told the player too much)")
# (v69, Josh: status mock-up 3) the energy bars on the status line's second
# line: 6 characters a hero, 2 units (4 hi-res px) each - an outline (top
# and bottom lines), filled where full; the 5th character has a tick on
# its left edge (the normal maximum, 8), the 6th the bar's end on its right.
# Codes $43-$45 plain (0, 1, 2 full), $46-$48 the tick's, $49-$4B the end's.
def _bar(n, tick=False, end=False):
    full = (0xFF << (8 - 4 * n)) & 0xFF
    rows = [0, 0xFF, full, full, full, full, 0xFF, 0]
    if tick: rows = [0x80] + [r | 0x80 for r in rows[1:7]] + [0x80]
    if end: rows = [rows[0]] + [r | 0x01 for r in rows[1:7]] + [rows[7]]
    return rows
_BARS = [b for kind in ({}, {"tick": True}, {"end": True}) for n in range(3) for b in _bar(n, **kind)]
lines.append("bar_glyphs: .byte " + ",".join(f"${b:02X}" for b in _BARS)
             + "   ; (v69) -> FONTRAM codes $43-$4B, just after icon_glyphs")
lines.append(f"ICON_BYTES = {24 + len(_BARS)}")
lines.append("BAR_C = $43")
lines.append("BAR_TICK = $46")
lines.append("BAR_END = $49")
def _clocks(row):                                 # hi-res byte -> 4 colour clocks
    return [bool(row >> (6 - 2 * c) & 3) for c in range(4)]
# hearts: players 0-2, normal width: the heart's colour clocks in bits 7-4
lines.append("st_heart: .byte " + ",".join(
    f"${sum(1 << (7 - c) for c, on in enumerate(_clocks(r)) if on):02X}" for r in _HEART))
lines.append(".segment \"RODATA\"")
lines.append("st_hpos: .byte " + ",".join(str(48 + 4 * k) for k in _hearts) + ", 48   ; HPOSP0-3")
lines.append(f"ST_ROW = {VOFF + 192 + 4}         ; its first line's row in player memory (VOFF + y; 4 blank lines first, v54)")
lines.append("COL_STATBG = $90       ; status line: deep blue...")
lines.append("COL_STATFG = $0C       ; ...light text")
lines.append("COL_STHEART = $40      ; hearts' sprites: red (the icon: red hue, the text's brightness)")
lines.append("COL_STCLOCK = $40      ; the clock, flashing in its last minute: red")
open(os.path.join(OUT, "citadel_assets.inc"), "w").write("\n".join(lines) + "\n")

charset = []
for code in range(128):
    charset += GLYPHS.get(code, [0] * 8)
with open(os.path.join(OUT, "citadel_charset.inc"), "w") as f:
    f.write("; generated by tools/citadel/make_assets.py - 128 mode-4 characters\n")
    for i in range(0, 1024, 16):
        f.write("  .byte " + ",".join(f"${b:02X}" for b in charset[i:i + 16]) + "\n")

# --------------------------------------------------------------------------
# previews (approximate colors)
RGB = {0: (0, 0, 0), 1: (60, 90, 150), 2: (120, 160, 220), 3: (190, 60, 40),
       "grey": (120, 120, 120)}
img = Image.new("RGB", (168 * len(ROOMS) - 8, 192))
for i, room in enumerate(ROOMS):
    for ry, r in enumerate(room["map"]):
        for cx in range(len(r)):
            code = cell_code(i, ry, cx)
            bits = GLYPHS[code & 0x7F]
            for y in range(8):
                for x in range(4):
                    v = (bits[y] >> (6 - 2 * x)) & 3
                    rgb = RGB["grey"] if v == 3 and code & INVERSE else RGB[v]
                    img.putpixel((168 * i + cx * 4 + x, ry * 8 + y), rgb)
img.resize((img.width * 4, 384 * 2), Image.NEAREST).save(
    os.path.join(ROOT, "previews", "citadel_room.png"))
SP = {"o": (232, 128, 40), "g": (72, 72, 72), "s": (240, 180, 140), ".": (0, 0, 0)}
SP["r"] = (150, 20, 20)
sheet = Image.new("RGB", (len(ORDER) * 20 - 4, 20), (40, 40, 60))
for i, k in enumerate(ORDER):
    x0 = i * 20
    if k in DEATH:
        for y, r in enumerate(DEATH[k]["blood"]):   # double width, under the body
            for x, c in enumerate(r):
                if c == "r":
                    sheet.putpixel((x0 + 2 * x, y), SP[c])
                    sheet.putpixel((x0 + 2 * x + 1, y), SP[c])
        rows = DEATH[k]["body"]
    else:
        rows = FRAMES[k]
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                sheet.putpixel((x0 + 4 + x, y), SP[c])
# mode-4 pixels are twice as wide as tall: scale 16 x 8
sheet.resize((sheet.width * 16, sheet.height * 8), Image.NEAREST).save(os.path.join(ROOT, "previews", "jake_frames.png"))
print("assets written")
