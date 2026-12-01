"""Exact Python copy of Jake's movement code and the elevator in
src/citadel.s (ReadInput, Elevator, Physics, Squash, DeathStep).

Same integer math, same 8-bit / 16-bit wrap-around, same order of steps,
so a planner (tools/citadel/reach.py) can try thousands of moves quickly.
tests/test_physics_model.py runs random input through this model and the
real cartridge side by side and fails on any difference - if you change
src/citadel.s, change this file to match.
"""
from dataclasses import dataclass, field, replace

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
DUCK_MAX = 0x0080
NEG_DUCK_MAX = 0x10000 - DUCK_MAX
DUCK_TOP = 8
EV_W = 16
DEAD_FRAMES = 90
FALL_MAX = 90            # a fall longer than this kills (Josh, after v15)

UP, DOWN, LEFT, RIGHT = 1, 2, 4, 8      # stick bits as pushed (active high)
KEY = 16                                # the space bar (switch heroes)
FIRE = 32                               # the fire button
DRONE_HP, BOMB_EVERY, BOMB_V, SHOT_V, FLASH_FR, BOOM_FR = 3, 60, 2, 3, 8, 48
ARRIVE = {"left": (18, 9, 0), "right": (135, 144, 153)}   # = rooms.ARRIVE
ARRIVE_Y = 156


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
    down_held: int = 0
    ducking: int = 0
    ev_y: int = 0
    ev_t: int = 0
    ev_s: int = 0        # 0 wait bottom, 1 rising, 2 wait top, 3 sinking
    on_ev: int = 0
    dead: int = 0        # squashed: death sequence playing
    dead_t: int = 0
    room: int = 0        # current room
    xfer: int = 0        # frames left drawing a new room (play paused)
    ent_x: int = 0       # where Jake came into the room: he respawns here
    ent_y: int = 0
    ftop: int = 0        # highest point (smallest py) since last on the ground
    act: int = 0         # hero in control: 0 Jake, 1 Ace, 2 Max
    swreq: int = 0       # space bar pressed this frame
    hx0: int = 0         # where each hero waits
    hx1: int = 0
    hx2: int = 0
    hy0: int = 0
    hy1: int = 0
    hy2: int = 0
    hface0: int = 0
    hface1: int = 0
    hface2: int = 0
    e2_y: int = 0        # the room's second lift (if any); the first is ev_y...
    e2_t: int = 0
    e2_s: int = 0
    # combat (the cartridge's 'cs' block, in order)
    locked: int = 0      # the room's barred door is shut
    d_hp: int = 0        # drone: hits left
    d_x: int = 0
    d_dir: int = 0
    d_flash: int = 0
    d_boom: int = 0
    b_t: int = 0         # frames to the next bomb
    b_on: int = 0
    b_x: int = 0
    b_y: int = 0
    s_on: int = 0        # the hero's shot
    s_x: int = 0
    s_y: int = 0
    s_dir: int = 0
    fprev: int = 0
    fedge: int = 0
    rsolved0: int = 0    # per room: its challenge is done
    rsolved1: int = 0
    rsolved2: int = 0
    rsolved3: int = 0
    rsolved4: int = 0
    rsolved5: int = 0
    rsolved6: int = 0
    rsolved7: int = 0
    # working values (not part of the compared state): this frame's lift
    # movements, overlap before the x move, which lift ev_* is now
    ev_dy: int = field(default=0, compare=False)
    e2_dy: int = field(default=0, compare=False)
    lov: int = field(default=0, compare=False)
    lov2: int = field(default=0, compare=False)
    lcur: int = field(default=0, compare=False)
    pfeet: int = field(default=0, compare=False)


NO_LIFT = dict(x=0, top=0, bottom=0, wait_bottom=1, wait_top=1)
DOOR_RIGHT = 154         # px at or past this (and below 240) = through the right door
DOOR_LEFT = 240          # px wrapped to here or past = through the left door
XFER_FRAMES = 6          # 4 frames drawing the room, 2 drawing the waiting heroes
SWITCH_FRAMES = 2        # switching heroes: 2 frames redrawing the waiting two


class Room:
    """One room. Rooms joined by doors belong to a World; a Room made on its
    own is a world of one (no doors)."""

    def __init__(self, rows, elevators, spawn=(0, 0), solid="#=x", exits=None, drone=None):
        # 1 solid, 0 air, 2 a barred door's barrier (solid while locked)
        self.flat = [1 if c in solid else 2 if c == "B" else 0 for r in rows for c in r]
        self.drone = drone               # dict(x0, x1, y, start) or None
        self.locked = 0
        if isinstance(elevators, dict):
            elevators = [elevators]
        # dict(x, top, bottom, wait_bottom, wait_top) each; a missing second
        # lift is a dummy, as in the cartridge's tables
        self.lifts = list(elevators) + [NO_LIFT] * (2 - len(elevators))
        self.nlifts = len(elevators)
        self.ev = self.lifts[0]          # the current lift (SwapLift)
        self.spawn = spawn               # where Jake starts (first room) / test spawn
        self.exits = dict(exits or {})   # side -> room index
        self.index = 0
        self.world = World([self])

    def probe(self, y, col):
        row = (y & 0xFF) >> 3
        if row > 23:
            row = 23
        i = row * 40 + col
        v = self.flat[i] if i < len(self.flat) else 1
        return self.locked if v == 2 else v

    def start(self, x, y, heroes=None):
        """State right after boot: the hero in control at (x, y) in this
        room, its lift waiting at the bottom; heroes = [(x, y)] * 3 where
        the three start (default: all at (x, y))."""
        s = S(px=x, py=y, room=self.index, ftop=y)
        for k, (hx, hy) in enumerate(heroes or [(x, y)] * 3):
            _set_hero(s, k, hx, hy, 0)
        _set_room(self, s)
        return s


def _hero(s, k):
    return getattr(s, f"hx{k}"), getattr(s, f"hy{k}"), getattr(s, f"hface{k}")


def _set_hero(s, k, x, y, face):
    setattr(s, f"hx{k}", x)
    setattr(s, f"hy{k}", y)
    setattr(s, f"hface{k}", face)


class World:
    def __init__(self, rooms):
        self.rooms = rooms
        for i, r in enumerate(rooms):
            r.index, r.world = i, self

    @classmethod
    def from_rooms(cls, defs, solid="#=x"):
        """From rooms.ROOMS."""
        return cls([Room(d["map"], d["elevators"], solid=solid, exits=d["exits"],
                         drone=d.get("drone")) for d in defs])


def _set_room(room, s):
    """SetRoom: the room's lifts reset to waiting at the bottom; Jake's
    position becomes where he respawns."""
    a, b = room.lifts
    s.ev_y, s.ev_s, s.ev_t = a["bottom"], 0, a["wait_bottom"]
    s.e2_y, s.e2_s, s.e2_t = b["bottom"], 0, b["wait_bottom"]
    s.on_ev = 0
    s.lcur = 0
    room.ev = room.lifts[0]
    # combat: no shot, no bomb; the room's drone unless already destroyed
    s.s_on = s.b_on = s.d_hp = s.d_boom = s.d_flash = s.locked = 0
    s.d_dir, s.b_t = 1, BOMB_EVERY
    s.d_x = room.drone["start"] if room.drone else 0
    if room.drone and not getattr(s, f"rsolved{room.index}"):
        s.d_hp, s.locked = DRONE_HP, 1
    room.locked = s.locked
    s.ent_x, s.ent_y = s.px, s.py


def _swap(room, s):
    """SwapLift: the other lift becomes the current one."""
    s.ev_y, s.e2_y = s.e2_y, s.ev_y
    s.ev_t, s.e2_t = s.e2_t, s.ev_t
    s.ev_s, s.e2_s = s.e2_s, s.ev_s
    s.ev_dy, s.e2_dy = s.e2_dy, s.ev_dy
    s.lov, s.lov2 = s.lov2, s.lov
    s.lcur ^= 1
    room.ev = room.lifts[s.lcur]


def _both(room, s, rule):
    """Run rule(room, s) for the first lift, then for the second (if any)."""
    r = rule(room, s)
    if room.nlifts == 2:
        _swap(room, s)
        r2 = rule(room, s)
        _swap(room, s)
        return r, r2
    return r, None


def _side_hit(room, s, col):
    probes = (DUCK_TOP, 13, 19) if s.ducking else (0, 6, 13, 19)
    for dy in probes:
        if room.probe((s.py + dy) & 0xFF, col):
            return True
    return False


def _row_hit(room, s, y):
    return room.probe(y, ((s.px + 1) & 0xFF) >> 2) or room.probe(y, ((s.px + 6) & 0xFF) >> 2)


def _box_top(s):
    return (s.py + DUCK_TOP) & 0xFF if s.ducking else s.py


def elevator(room, s):
    """Advance the lift one frame; returns its movement (-1, 0, +1)."""
    ev = room.ev
    if s.ev_s == 0:
        s.ev_t = (s.ev_t - 1) & 0xFF
        if s.ev_t == 0:
            s.ev_s = 1
        return 0
    if s.ev_s == 1:
        s.ev_y = (s.ev_y - 1) & 0xFF
        if s.ev_y == ev["top"]:
            s.ev_s, s.ev_t = 2, ev["wait_top"]
        return -1
    if s.ev_s == 2:
        s.ev_t = (s.ev_t - 1) & 0xFF
        if s.ev_t == 0:
            s.ev_s = 3
        return 0
    s.ev_y = (s.ev_y + 1) & 0xFF
    if s.ev_y == ev["bottom"]:
        s.ev_s, s.ev_t = 0, ev["wait_bottom"]
    return 1


def _death_step(room, s):
    if s.on_ev:                       # crushed on a lift: remains ride it
        s.py = ((s.e2_y if s.on_ev == 2 else s.ev_y) - 20) & 0xFF
    s.dead_t = (s.dead_t + 1) & 0xFF
    if s.dead_t >= DEAD_FRAMES:
        s.dead = s.dead_t = 0
        s.px_f = s.py_f = s.vx = s.vy = 0
        s.grounded = s.coyote = s.jbuf = s.ducking = s.on_ev = s.facing = 0
        s.px, s.py = s.ent_x, s.ent_y
        s.ftop = s.py


def _lift_x(room, s):
    """LiftX: the box overlaps the lift sideways."""
    if not room.nlifts:
        return False
    ev = room.ev
    return ((s.px + 6) & 0xFF) >= ev["x"] and ((s.px + 1) & 0xFF) < ev["x"] + EV_W


def _lift_box(room, s):
    """LiftBox: the box overlaps the lift's 4-line body."""
    if not _lift_x(room, s):
        return False
    if ((s.ev_y + 3) & 0xFF) < _box_top(s):
        return False
    if ((s.py + 19) & 0xFF) < s.ev_y:
        return False
    return True


GRACE = 2   # px of a box edge a crush may catch before it counts (Josh)


def _lift_grace(room, s):
    """LiftGrace: lift over at most GRACE px of the box edge -> nudge clear."""
    ev = room.ev
    saved = s.px
    if ((s.px + 3) & 0xFF) >= ev["x"] + EV_W // 2:
        if ((ev["x"] + EV_W - 1 - s.px) & 0xFF) > GRACE:
            return False
        s.px = (ev["x"] + EV_W - 1) & 0xFF
    else:
        if ((s.px + 7 - ev["x"]) & 0xFF) > GRACE:
            return False
        s.px = (ev["x"] - 7) & 0xFF
    if not _fit_or_duck(room, s):            # no room there: no grace (Josh, v14)
        s.px = saved
        return False
    s.px_f = 0
    return True


def _ceil_grace(room, s, top):
    """CeilGrace: the ceiling catches one box edge by at most GRACE px ->
    nudge clear under the open side."""
    saved = s.px
    left = room.probe(top, ((s.px + 1) & 0xFF) >> 2)
    right = room.probe(top, ((s.px + 6) & 0xFF) >> 2)
    if left and right:
        return False
    if left:
        ov = (4 - ((s.px + 1) & 3)) & 0xFF
        if ov > GRACE:
            return False
        s.px = (s.px + ov) & 0xFF
    else:
        ov = ((s.px + 6) & 3) + 1
        if ov > GRACE:
            return False
        s.px = (s.px - ov) & 0xFF
    if not _box_clear(room, s):              # nudged into another tile: no grace
        s.px = saved
        return False
    s.px_f = 0
    return True


def _box_clear(room, s):
    """BoxClear: neither edge column of the box touches a tile."""
    return not (_side_hit(room, s, ((s.px + 1) & 0xFF) >> 2)
                or _side_hit(room, s, ((s.px + 6) & 0xFF) >> 2))


def _fit_or_duck(room, s):
    """FitOrDuck: clear standing, or else squatting (stays squatting)."""
    if _box_clear(room, s):
        return True
    if s.ducking:
        return False
    s.ducking = 1
    if _box_clear(room, s):
        return True
    s.ducking = 0
    return False


def _squash_lift(room, s):
    """A descending lift crushes Jake on the ground; in mid-air it knocks
    him down ahead of it. (Not the lift he rides.)"""
    if s.on_ev == s.lcur + 1 or s.ev_dy != 1 or not _lift_box(room, s):
        return
    if s.grounded:
        if _lift_grace(room, s):
            return
        s.dead, s.dead_t = 1, 0
        return
    s.py = (s.ev_y + 4) & 0xFF
    s.py_f = 0
    if s.vy & 0x8000 or s.vy < 0x100:
        s.vy = 0x100


def step(where, s, stick):
    """One frame: ReadInput, then (while a new room is being drawn) just
    the transfer, or the lifts and Physics + Squash (or the death sequence
    while squashed), exactly as the 6502 does. 'where' is a World or any
    Room of it; the current room is s.room."""
    world = where if isinstance(where, World) else where.world
    room = world.rooms[s.room]
    room.ev = room.lifts[0]
    room.locked = s.locked
    s = replace(s)
    s.lcur = 0
    _read_input(s, stick)
    s.swreq = 1 if stick & KEY else 0
    fire = 1 if stick & FIRE else 0
    s.fedge = 1 if fire and not s.fprev else 0
    s.fprev = fire
    if s.xfer:
        s.xfer -= 1
        return s
    if room.nlifts:
        s.ev_dy = elevator(room, s)
        if room.nlifts == 2:
            _swap(room, s)
            s.ev_dy = elevator(room, s)
            _swap(room, s)
    _combat(room, s)
    room.locked = s.locked
    if s.dead:
        _death_step(room, s)
        return s
    _switch(room, s)
    if s.xfer:
        return s                                 # switched: paused while redrawing
    s = _physics(room, s)
    room = world.rooms[s.room]
    room.ev = room.lifts[0]
    room.locked = s.locked
    _both(room, s, _squash_lift)
    return s


def _combat(room, s):
    """Combat: the drone patrols and bombs, the shot flies, fire shoots."""
    d = room.drone or dict(x0=0, x1=0, y=0, start=0)
    if s.d_hp:
        s.d_x = (s.d_x + (1 if s.d_dir == 1 else -1)) & 0xFF
        if s.d_x == d["x1"]:
            s.d_dir = 0xFF
        if s.d_x == d["x0"]:
            s.d_dir = 1
        if s.d_flash:
            s.d_flash -= 1
        s.b_t = (s.b_t - 1) & 0xFF
        if s.b_t == 0:
            s.b_t = BOMB_EVERY
            if not s.b_on:
                s.b_on, s.b_x, s.b_y = 1, (s.d_x + 3) & 0xFF, (d["y"] + 8) & 0xFF
    elif s.d_boom:
        s.d_boom -= 1
    if s.b_on:
        s.b_y = (s.b_y + BOMB_V) & 0xFF
        if s.b_y >= 192 or room.probe((s.b_y + 3) & 0xFF, s.b_x >> 2):
            s.b_on = 0
        elif not s.dead and _bomb_hits(s):
            s.dead, s.dead_t = 1, 0
            s.b_on = 0
    if s.s_on:
        s.s_x = (s.s_x + SHOT_V if s.s_dir == 1 else s.s_x - SHOT_V) & 0xFF
        if s.s_x >= 159 or room.probe(s.s_y, s.s_x >> 2):
            s.s_on = 0
        elif _shot_hits(s, d):
            s.d_hp -= 1
            s.d_flash = FLASH_FR
            if s.d_hp == 0:
                s.d_boom = BOOM_FR
                s.locked = 0
                s.b_on = 0
                setattr(s, f"rsolved{s.room}", 1)
            s.s_on = 0
    if s.fedge and not s.dead and not s.s_on and room.nlifts != 2:
        s.s_on = 1
        if s.facing == 0:
            s.s_dir, s.s_x = 1, (s.px + 7) & 0xFF
        else:
            s.s_dir, s.s_x = 0xFF, (s.px - 1) & 0xFF
        s.s_y = (s.py + (13 if s.ducking else 8)) & 0xFF


def _bomb_hits(s):
    return (((s.b_x + 1) & 0xFF) > s.px and ((s.px + 6) & 0xFF) >= s.b_x
            and _box_top(s) <= ((s.b_y + 3) & 0xFF) and ((s.py + 19) & 0xFF) >= s.b_y)


def _shot_hits(s, d):
    return (s.d_hp and ((s.s_x + 1) & 0xFF) >= s.d_x and ((s.d_x + 7) & 0xFF) >= s.s_x
            and ((s.s_y + 1) & 0xFF) >= d["y"] and ((d["y"] + 7) & 0xFF) >= s.s_y)


def _switch(room, s):
    """Switch: space -> the next hero takes over where he waits."""
    if not s.swreq or not s.grounded or s.on_ev or s.ducking:
        return
    if any(_both(room, s, _shaft_blocked)):
        return                                   # his drawing would meet a shaft
    _set_hero(s, s.act, s.px, s.py, s.facing)
    s.act = (s.act + 1) % 3
    s.px, s.py, s.facing = _hero(s, s.act)
    s.ent_x, s.ent_y, s.ftop = s.px, s.py, s.py
    s.px_f = s.py_f = s.vx = s.vy = s.jbuf = 0
    s.coyote = COYOTE_FR
    s.xfer = SWITCH_FRAMES


def _shaft_blocked(room, s):
    """ShaftClear (inverted): his 3 drawn cell columns overlap the lift's shaft."""
    if not room.nlifts:
        return False
    ev = room.ev
    cl = s.px & 0xFC
    return not (ev["x"] + EV_W - 1 < cl or ((cl + 11) & 0xFF) < ev["x"])


def _read_input(s, stick):
    d = 0
    if stick & LEFT:
        d = 0xFF
    if stick & RIGHT:
        d = 1
    s.dir = d
    s.down_held = 1 if stick & DOWN else 0
    s.held = 1 if stick & UP else 0
    if s.held and not s.prev_up:
        s.jbuf = JBUF_FR
    s.prev_up = s.held


def _ride(room, s):
    """Ride: carried by the (current) lift; True if crushed on a ceiling."""
    if not s.ev_dy:
        return False
    dy = 1 if s.ev_dy == 1 else -1
    s.py = (s.py + dy) & 0xFF
    if dy < 0 and _row_hit(room, s, _box_top(s)) and not _ceil_grace(room, s, _box_top(s)):
        # crushed against the ceiling; remains squeezed onto the lift
        s.dead, s.dead_t = 1, 0
        s.px, s.px_f = (room.ev["x"] + 4) & 0xFF, 0
        s.vx = s.vy = 0
        return True
    return False


def _side_push(room, s):
    """SidePush: walking into the (current) lift's side stops him flush."""
    ev = room.ev
    if s.vx and not s.lov and _lift_box(room, s):
        if not s.vx & 0x8000:
            s.px, s.px_f = (ev["x"] - 7) & 0xFF, 0xFF
        else:
            s.px, s.px_f = (ev["x"] + EV_W - 1) & 0xFF, 0
        s.vx = 0


def _land_lift(room, s):
    """LandLift: land on the (current) lift; True if he did."""
    feet = (s.py + 20) & 0xFF
    if (_lift_x(room, s) and ((s.ev_y + 3) & 0xFF) >= s.pfeet and feet >= s.ev_y
            and not _row_hit(room, s, (s.ev_y - 1) & 0xFF)):
        s.py = (s.ev_y - 20) & 0xFF
        s.py_f = 0
        s.vy = 0
        s.grounded = 1
        s.on_ev = 1 + s.lcur
        return True
    return False


def _head_lift(room, s):
    """HeadLift: head bump on the (current) lift's underside."""
    if _lift_x(room, s):
        bottom = (s.ev_y + 3) & 0xFF
        if s.py <= bottom and ((s.pfeet - 20) & 0xFF) > bottom:
            s.py = (s.ev_y + 4) & 0xFF
            s.py_f = 0
            s.vy = 0


def _physics(room, s):
    """Physics: exactly as the 6502 routine."""
    wasg = s.grounded

    # ---- ride the elevator ----
    if s.on_ev:
        if s.on_ev == 2:
            _swap(room, s)
            crushed = _ride(room, s)
            _swap(room, s)
        else:
            crushed = _ride(room, s)
        if crushed:
            return s

    # ---- duck ----
    if s.ducking:
        if not (s.down_held and s.grounded):
            if not _row_hit(room, s, s.py) and not _row_hit(room, s, (s.py + 7) & 0xFF):
                s.ducking = 0
    else:
        s.ducking = 1 if (s.down_held and s.grounded) else 0
    maxv, negmax = (DUCK_MAX, NEG_DUCK_MAX) if s.ducking else (WALK_MAX, NEG_WALK_MAX)

    # ---- horizontal velocity ----
    acc, dec = (GROUND_ACCEL, GROUND_DECEL) if s.grounded else (AIR_ACCEL, AIR_DECEL)
    vx = s.vx
    if s.dir == 1:
        s.facing = 0
        if vx & 0x8000:
            vx = (vx + dec) & 0xFFFF
        vx = (vx + acc) & 0xFFFF
        if not vx & 0x8000 and vx >= maxv:
            vx = maxv
    elif s.dir == 0xFF:
        s.facing = 1
        if not vx & 0x8000 and vx != 0:
            vx = (vx - dec) & 0xFFFF
        vx = (vx - acc) & 0xFFFF
        if vx & 0x8000 and vx < negmax:
            vx = negmax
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
    if s.jbuf and not s.ducking and (s.grounded or s.coyote):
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
    s.lov = _lift_box(room, s)
    if room.nlifts == 2:
        _swap(room, s)
        s.lov = _lift_box(room, s)
        _swap(room, s)
    x16 = ((s.px << 8) | s.px_f) + s.vx
    s.px, s.px_f = (x16 >> 8) & 0xFF, x16 & 0xFF
    if s.px >= DOOR_RIGHT:                       # through a door
        side = "left" if s.px >= DOOR_LEFT else "right"
        if side in room.exits:
            s.room = room.exits[side]
            # all three come through, single file (Josh)
            spots = ARRIVE["right" if side == "left" else "left"]
            s.px, s.px_f = spots[0], 0
            _set_hero(s, (s.act + 1) % 3, spots[1], ARRIVE_Y, s.facing)
            _set_hero(s, (s.act + 2) % 3, spots[2], ARRIVE_Y, s.facing)
            _set_room(room.world.rooms[s.room], s)
            s.xfer = XFER_FRAMES
            return s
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
    # the lifts are solid at the sides
    _both(room, s, _side_push)

    # ---- move y ----
    s.pfeet = (s.py + 20) & 0xFF
    y16 = ((s.py << 8) | s.py_f) + s.vy
    s.py, s.py_f = (y16 >> 8) & 0xFF, y16 & 0xFF
    if not s.vy & 0x8000:
        landed = _land_lift(room, s)
        if not landed and room.nlifts == 2:
            _swap(room, s)
            landed = _land_lift(room, s)
            _swap(room, s)
        if not landed:
            s.on_ev = 0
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
        s.on_ev = 0
        t = s.py
        if _row_hit(room, s, t):
            s.py = ((t & 0xF8) + 8) & 0xFF
            s.py_f = 0
            s.vy = 0
        _both(room, s, _head_lift)            # lifts' undersides are solid too

    # ---- fall damage, coyote ----
    if s.grounded:
        if not wasg and s.py >= s.ftop and s.py - s.ftop > FALL_MAX:
            s.dead, s.dead_t = 1, 0                # killed by the fall
        s.ftop = s.py
        s.coyote = COYOTE_FR
    else:
        if s.py < s.ftop:
            s.ftop = s.py
        if s.coyote:
            s.coyote -= 1
    return s
