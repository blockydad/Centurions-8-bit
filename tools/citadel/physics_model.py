"""Exact Python copy of Jake's movement code in src/citadel.s.

Same integer math, same 8-bit / 16-bit wrap-around, same order of steps,
so a planner (tools/citadel/reach.py) can try thousands of jumps quickly.
tests/test_physics_model.py runs random input through this model and the
real cartridge side by side and fails on any difference - if you change
src/citadel.s, change this file to match.
"""
from dataclasses import dataclass, replace

# tuning: must equal src/citadel.s
WALK_MAX = 0x0140
NEG_WALK_MAX = 0x10000 - WALK_MAX
GROUND_ACCEL = 0x28
GROUND_DECEL = 0x40
AIR_ACCEL = 0x18
AIR_DECEL = 0x08
JUMP_V = 0x10000 - 0x0300
G_HOLD = 0x26
G_RELEASE = 0x70
G_FALL = 0x50
MAX_FALL = 0x0400
COYOTE_FR = 5
JBUF_FR = 6

UP, DOWN, LEFT, RIGHT = 1, 2, 4, 8      # stick bits as pushed (active high)


@dataclass
class S:
    px_f: int = 0
    px: int = 0
    py_f: int = 0
    py: int = 0
    vx: int = 0          # 16-bit two's complement
    vy: int = 0
    grounded: int = 0
    coyote: int = 0
    jbuf: int = 0
    held: int = 0
    prev_up: int = 0
    dir: int = 0         # 0xFF left, 0 none, 1 right
    facing: int = 0


def standing(x, y):
    return S(px=x, py=y, grounded=1, coyote=COYOTE_FR)


class Room:
    def __init__(self, rows, solid="#=x"):
        self.flat = [1 if c in solid else 0 for r in rows for c in r]

    def probe(self, y, col):
        row = (y & 0xFF) >> 3
        if row > 23:
            row = 23
        i = row * 40 + col
        return self.flat[i] if i < len(self.flat) else 1


def _side_hit(room, s, col):
    for dy in (0, 6, 13, 19):
        if room.probe((s.py + dy) & 0xFF, col):
            return True
    return False


def _row_hit(room, s, y):
    return room.probe(y, ((s.px + 1) & 0xFF) >> 2) or room.probe(y, ((s.px + 6) & 0xFF) >> 2)


def step(room, s, stick):
    """One frame: ReadInput + Physics, exactly as the 6502 code does."""
    s = replace(s)
    # ---- ReadInput ----
    d = 0
    if stick & LEFT:
        d = 0xFF
    if stick & RIGHT:
        d = 1
    s.dir = d
    s.held = 1 if stick & UP else 0
    if s.held and not s.prev_up:
        s.jbuf = JBUF_FR
    s.prev_up = s.held

    # ---- horizontal velocity ----
    acc, dec = (GROUND_ACCEL, GROUND_DECEL) if s.grounded else (AIR_ACCEL, AIR_DECEL)
    vx = s.vx
    if s.dir == 1:
        s.facing = 0
        if vx & 0x8000:
            vx = (vx + dec) & 0xFFFF
        vx = (vx + acc) & 0xFFFF
        if not vx & 0x8000 and vx >= WALK_MAX:
            vx = WALK_MAX
    elif s.dir == 0xFF:
        s.facing = 1
        if not vx & 0x8000 and vx != 0:
            vx = (vx - dec) & 0xFFFF
        vx = (vx - acc) & 0xFFFF
        if vx & 0x8000 and vx < NEG_WALK_MAX:
            vx = NEG_WALK_MAX
    else:
        if vx & 0x8000:
            vx = (vx + dec) & 0xFFFF
            if not vx & 0x8000:
                vx = 0
        elif vx != 0:
            vx = (vx - dec) & 0xFFFF
            if vx & 0x8000:
                vx = 0
    s.vx = vx

    # ---- jump ----
    if s.jbuf and (s.grounded or s.coyote):
        s.vy = JUMP_V
        s.grounded = s.coyote = s.jbuf = 0
    if s.jbuf:
        s.jbuf -= 1

    # ---- gravity ----
    if s.vy & 0x8000:
        g = G_HOLD if s.held else G_RELEASE
    else:
        g = G_FALL
    s.vy = (s.vy + g) & 0xFFFF
    if not s.vy & 0x8000 and s.vy >= MAX_FALL:
        s.vy = MAX_FALL

    # ---- move x ----
    x16 = ((s.px << 8) | s.px_f) + s.vx
    s.px, s.px_f = (x16 >> 8) & 0xFF, x16 & 0xFF
    if s.vx:
        if not s.vx & 0x8000:
            col = ((s.px + 6) & 0xFF) >> 2
            if _side_hit(room, s, col):
                s.px = (col * 4 - 7) & 0xFF
                s.vx = 0
                s.px_f = 0xFF
        else:
            col = ((s.px + 1) & 0xFF) >> 2
            if _side_hit(room, s, col):
                s.px = (col * 4 + 3) & 0xFF
                s.px_f = 0
                s.vx = 0

    # ---- move y ----
    y16 = ((s.py << 8) | s.py_f) + s.vy
    s.py, s.py_f = (y16 >> 8) & 0xFF, y16 & 0xFF
    if not s.vy & 0x8000:
        t = (s.py + 20) & 0xFF
        if _row_hit(room, s, t):
            s.py = ((t & 0xF8) - 20) & 0xFF
            s.py_f = 0
            s.vy = 0
            s.grounded = 1
        else:
            s.grounded = 0
    else:
        s.grounded = 0
        t = s.py
        if _row_hit(room, s, t):
            s.py = ((t & 0xF8) + 8) & 0xFF
            s.py_f = 0
            s.vy = 0

    # ---- coyote ----
    if s.grounded:
        s.coyote = COYOTE_FR
    elif s.coyote:
        s.coyote -= 1
    return s
